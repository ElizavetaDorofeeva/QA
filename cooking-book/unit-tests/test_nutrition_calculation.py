import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from main import (
    app, Base, get_db, ProductDB, RecipeDB, RecipeProductDB,
    calculate_nutrition, validate_bju_sum_100g, RecipeProductItem
)

# ==========================================
# ФИКСТУРЫ
# ==========================================

SQLALCHEMY_DATABASE_URL = "sqlite:///./recipes.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="module")
def client():
    """Тестовый клиент с изолированной БД"""
    Base.metadata.create_all(bind=engine)
    
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()
    
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db():
    """Чистая сессия БД для каждого теста"""
    db = TestingSessionLocal()
    yield db
    # Cleanup
    db.query(RecipeProductDB).delete()
    db.query(RecipeDB).delete()
    db.query(ProductDB).delete()
    db.commit()
    db.close()


@pytest.fixture
def create_product(db):
    """Хелпер для создания тестового продукта"""
    def _create(name: str, calories: float, proteins: float, fats: float, carbs: float, **kwargs):
        product = ProductDB(
            name=name,
            calories=calories,
            proteins=proteins,
            fats=fats,
            carbs=carbs,
            category=kwargs.get("category", "Мясной"),
            **{k: v for k, v in kwargs.items() if k != "category"}
        )
        db.add(product)
        db.commit()
        db.refresh(product)
        return product
    return _create


# ==========================================
# ТЕСТЫ ФУНКЦИИ calculate_nutrition()
# ==========================================

class TestCalculateNutrition_EquivalencePartitioning:
    """Эквивалентное разбиение: классы входных данных"""
    
    # === ЭКВИВАЛЕНТНЫЙ КЛАСС 1: Один продукт ===
    
    def test_single_product_exact_100g(self, db, create_product):
        """EP-1.1: Продукт ровно 100г — КБЖУ должны совпасть 1:1"""
        p = create_product("Яйцо", calories=155, proteins=13, fats=11, carbs=1)
        items = [RecipeProductItem(product_id=p.id, quantity=100.0)]
        
        cal, prot, fat, carb = calculate_nutrition(db, items)
        
        assert cal == 155.0
        assert prot == 13.0
        assert fat == 11.0
        assert carb == 1.0
    
    def test_single_product_scaled_quantity(self, db, create_product):
        """EP-1.2: Продукт с масштабируемым количеством (пропорциональный расчёт)"""
        p = create_product("Молоко", calories=60, proteins=3, fats=3.5, carbs=4.7)
        items = [RecipeProductItem(product_id=p.id, quantity=250.0)]  # 2.5x
        
        cal, prot, fat, carb = calculate_nutrition(db, items)
        
        assert cal == 150.0    # 60 * 2.5
        assert prot == 7.5     # 3 * 2.5
        assert abs(fat - 8.75) < 0.01     # 3.5 * 2.5
        assert abs(carb - 11.75) < 0.01   # 4.7 * 2.5
    
    # === ЭКВИВАЛЕНТНЫЙ КЛАСС 2: Несколько продуктов ===
    
    def test_multiple_products_summation(self, db, create_product):
        """EP-2: Суммирование КБЖУ нескольких продуктов"""
        p1 = create_product("Гречка", calories=330, proteins=13, fats=3, carbs=62)
        p2 = create_product("Масло", calories=750, proteins=0, fats=82, carbs=1)
        
        items = [
            RecipeProductItem(product_id=p1.id, quantity=150.0),  # 1.5x гречки
            RecipeProductItem(product_id=p2.id, quantity=20.0),   # 0.2x масла
        ]
        
        cal, prot, fat, carb = calculate_nutrition(db, items)
        
        # Гречка 150г: 495 ккал, 19.5 бел, 4.5 жир, 93 угл
        # Масло 20г: 150 ккал, 0 бел, 16.4 жир, 0.2 угл
        # Итого: 645 ккал, 19.5 бел, 20.9 жир, 93.2 угл
        assert cal == 645.0
        assert prot == 19.5
        assert abs(fat - 20.9) < 0.1  # float comparison
        assert abs(carb - 93.2) < 0.1
    
    # === ЭКВИВАЛЕНТНЫЙ КЛАСС 3: Продукты с нулевыми значениями ===
    
    @pytest.mark.parametrize("field,value,expected", [
        ("calories", 0, 0.0),
        ("proteins", 0, 0.0),
        ("fats", 0, 0.0),
        ("carbs", 0, 0.0),
    ])
    def test_product_with_zero_nutrient(self, db, create_product, field, value, expected):
        """EP-3: Продукт с нулевым значением нутриента"""
        kwargs = {"calories": 50, "proteins": 10, "fats": 5, "carbs": 20}
        kwargs[field] = value
        p = create_product("Тест", **kwargs)
        
        items = [RecipeProductItem(product_id=p.id, quantity=100.0)]
        cal, prot, fat, carb = calculate_nutrition(db, items)
        
        result = {"calories": cal, "proteins": prot, "fats": fat, "carbs": carb}
        assert result[field] == expected
    
    # === ЭКВИВАЛЕНТНЫЙ КЛАСС 4: Некорректные данные ===
    
    def test_product_not_found(self, db):
        """EP-4.1: ID несуществующего продукта"""
        from fastapi import HTTPException
        
        items = [RecipeProductItem(product_id=99999, quantity=100.0)]
        
        with pytest.raises(HTTPException) as exc_info:
            calculate_nutrition(db, items)
        
        assert exc_info.value.status_code == 404
    
    def test_empty_products_list(self, db):
        """EP-4.2: Пустой список продуктов — возвращает нули"""
        cal, prot, fat, carb = calculate_nutrition(db, [])
        
        assert cal == 0.0
        assert prot == 0.0
        assert fat == 0.0
        assert carb == 0.0


class TestCalculateNutrition_BoundaryValueAnalysis:
    """Анализ граничных значений для количеств и расчётов"""
    
    # === ГРАНИЦЫ: КОЛИЧЕСТВО ПРОДУКТА ===
    
    @pytest.mark.parametrize("quantity, description", [
        (0.01, "Минимальное положительное количество"),
        (0.1, "Очень малое количество"),
        (1.0, "1 грамм — нижняя практическая граница"),
        (100.0, "Стандартная порция 100г"),
        (1000.0, "Большое количество 1кг"),
        (9999.9, "Максимально большое количество"),
    ])
    def test_quantity_boundaries(self, db, create_product, quantity, description):
        """BVA-1: Граничные значения количества продукта"""
        p = create_product("Тест", calories=100, proteins=10, fats=5, carbs=20)
        items = [RecipeProductItem(product_id=p.id, quantity=quantity)]
        
        cal, prot, fat, carb = calculate_nutrition(db, items)
        factor = quantity / 100.0
        
        # Проверка пропорциональности с учётом округления
        assert abs(cal - round(100 * factor, 2)) < 0.01
        assert abs(prot - round(10 * factor, 2)) < 0.01
        assert abs(fat - round(5 * factor, 2)) < 0.01
        assert abs(carb - round(20 * factor, 2)) < 0.01
    
    
    # === ГРАНИЦЫ: ЗНАЧЕНИЯ БЖУ ПРОДУКТА ===
    
    @pytest.mark.parametrize("bju_value, description", [
        (0.0, "Нижняя граница БЖУ = 0"),
        (0.01, "Минимальное положительное БЖУ"),
        (50.0, "Среднее значение БЖУ"),
        (99.99, "Близко к верхней границе"),
        (100.0, "Верхняя граница БЖУ = 100"),
    ])
    def test_bju_value_boundaries(self, db, create_product, bju_value, description):
        """BVA-3: Граничные значения нутриентов в продукте"""
        p = create_product(
            "Тест", 
            calories=200,
            proteins=bju_value, 
            fats=bju_value, 
            carbs=bju_value
        )
        items = [RecipeProductItem(product_id=p.id, quantity=100.0)]
        
        cal, prot, fat, carb = calculate_nutrition(db, items)
        
        assert prot == bju_value
        assert fat == bju_value
        assert carb == bju_value
    
    # === ГРАНИЦЫ: ОКРУГЛЕНИЕ РЕЗУЛЬТАТОВ ===
    
    def test_rounding_precision(self, db, create_product):
        """BVA-4: Проверка округления до 2 знаков после запятой"""
        # Продукт с "неудобными" значениями для проверки округления
        p = create_product("Тест", calories=100/3, proteins=10/3, fats=5/3, carbs=1/3)
        items = [RecipeProductItem(product_id=p.id, quantity=100.0)]
        
        cal, prot, fat, carb = calculate_nutrition(db, items)
        
        # Все значения должны быть округлены до 2 знаков
        assert cal == round(100/3, 2)
        assert prot == round(10/3, 2)
        assert fat == round(5/3, 2)
        assert carb == round(1/3, 2)
        
        # Проверка, что результат действительно имеет не более 2 знаков
        for val in [cal, prot, fat, carb]:
            assert round(val, 2) == val
    
    # === ГРАНИЦЫ: СУММА БЖУ НА 100Г ===
    
    @pytest.mark.parametrize("prot, fat, carb, portion, should_pass, description", [
        # Валидные случаи: сумма БЖУ на 100г ≤ 100
        (10, 5, 20, 100, True, "Сумма 35г на 100г порции"),
        (25, 25, 50, 100, True, "Сумма ровно 100г на 100г порции"),
        (100, 0, 0, 100, True, "Только белки, 100г на 100г"),
        (10, 5, 20, 200, True, "Сумма 35г на 200г порции = 17.5г/100г"),
        
        # Граничный случай с погрешностью
        (33.33, 33.33, 33.34, 100, True, "Сумма 100.00 (с плавающей точкой)"),
        
        # Невалидные: сумма > 100г на 100г порции
        (34, 34, 33, 100, False, "Сумма 101г на 100г порции"),
        (50, 50, 1, 100, False, "Сумма 101г (белки+жиры)"),
        (10, 5, 20, 30, False, "Сумма 35г на 30г порции = 116.7г/100г"),
    ])
    def test_validate_bju_sum_100g_boundaries(self, prot, fat, carb, portion, should_pass, description):
        """BVA-5: Граница валидации суммы БЖУ на 100г порции"""
        result = validate_bju_sum_100g(prot, fat, carb, portion)
        assert result == should_pass, f"Failed for: {description}"
    
    def test_bju_sum_edge_with_float_precision(self, db, create_product):
        """BVA-6: Погрешность плавающей точки на границе 100г/100г"""
        # Создаём рецепт где сумма БЖУ на 100г = 100.00 (с учётом округления)
        p1 = create_product("Белок", calories=0, proteins=33.33, fats=0, carbs=0)
        p2 = create_product("Жир", calories=0, proteins=0, fats=33.33, carbs=0)
        p3 = create_product("Углевод", calories=0, proteins=0, fats=0, carbs=33.34)
        
        items = [
            RecipeProductItem(product_id=p1.id, quantity=100.0),
            RecipeProductItem(product_id=p2.id, quantity=100.0),
            RecipeProductItem(product_id=p3.id, quantity=100.0),
        ]
        
        cal, prot, fat, carb = calculate_nutrition(db, items)
        # Общая порция = 300г, сумма БЖУ = 100г
        # На 100г порции: 100 / 300 * 100 = 33.33... < 100 ✓
        assert validate_bju_sum_100g(prot, fat, carb, 300.0) is True


# ==========================================
# ИНТЕГРАЦИОННЫЕ ТЕСТЫ ЧЕРЕЗ API
# ==========================================

class TestRecipeCreateWithAutoCalculation:
    """Тесты создания рецепта с автоматическим расчётом КБЖУ"""
    
    def test_auto_calculation_when_fields_omitted(self, client, db, create_product):
        """При отсутствии calories/proteins/fats/carbs — расчёт автоматический"""
        p1 = create_product("Овсянка", calories=389, proteins=17, fats=7, carbs=66)
        p2 = create_product("Мёд", calories=304, proteins=0, fats=0, carbs=82)
        
        recipe_data = {
            "name": "Овсянка с мёдом",
            "photos": [],
            "portion_size": 250.0,
            "category": "Десерт",  # ✅ Исправлено: была "Завтрак" (не в VALID_RECIPE_CATEGORIES)
            "flags": [],
            "products": [
                {"product_id": p1.id, "quantity": 80.0},   # 80г овсянки
                {"product_id": p2.id, "quantity": 30.0},    # 30г мёда
            ]
        }
        
        response = client.post("/recipes/", json=recipe_data)
        assert response.status_code == 201
        
        result = response.json()
        # Ожидаемые значения (расчёт):
        # Овсянка 80г: 311.2 ккал, 13.6 бел, 5.6 жир, 52.8 угл
        # Мёд 30г: 91.2 ккал, 0 бел, 0 жир, 24.6 угл
        # Итого: 402.4 ккал, 13.6 бел, 5.6 жир, 77.4 угл
        
        assert abs(result["calories"] - 402.4) < 0.1
        assert abs(result["proteins"] - 13.6) < 0.1
        assert abs(result["fats"] - 5.6) < 0.1
        assert abs(result["carbs"] - 77.4) < 0.1
    
    def test_manual_override_of_calculated_values(self, client, db, create_product):
        """Пользователь может переопределить авто-расчёт явным указанием КБЖУ"""
        p = create_product("Тест", calories=100, proteins=10, fats=5, carbs=20)
        
        recipe_data = {
            "name": "Рецепт с переопределением",
            "photos": [],
            "calories": 250,      # ✅ Исправлено: реалистичное значение
            "proteins": 20,       # ✅ Исправлено: 20+10+15 = 45 ≤ 100 (было 50+30+40=120 > 100)
            "fats": 10,
            "carbs": 15,
            "portion_size": 100.0,
            "category": "Десерт",
            "flags": [],
            "products": [
                {"product_id": p.id, "quantity": 100.0}
            ]
        }
        
        response = client.post("/recipes/", json=recipe_data)
        assert response.status_code == 201
        
        result = response.json()
        # Должны использоваться явные значения, а не расчётные
        assert result["calories"] == 250
        assert result["proteins"] == 20
        assert result["fats"] == 10
        assert result["carbs"] == 15
    
    def test_validation_rejects_impossible_bju(self, client, db, create_product):
        """Отклонение рецепта где сумма БЖУ > 100г на 100г порции"""
        # Продукт с экстремальными значениями
        p = create_product("Концентрат", calories=900, proteins=80, fats=15, carbs=10)
        
        recipe_data = {
            "name": "Невозможный рецепт",
            "photos": [],
            "portion_size": 50.0,  # Маленькая порция усугубляет проблему
            "category": "Десерт",
            "flags": [],
            "products": [
                {"product_id": p.id, "quantity": 100.0}  # 100г продукта в 50г порции
            ]
        }
        
        response = client.post("/recipes/", json=recipe_data)
        # Сумма БЖУ: 80+15+10 = 105г на 100г продукта
        # В порции 50г: 52.5г БЖУ → на 100г порции: 105г > 100 ❌
        assert response.status_code == 400
        assert "Сумма БЖУ на 100 г > 100" in response.json()["detail"]


# ==========================================
# PARAMETRIZED COMBO TESTS
# ==========================================

@pytest.mark.parametrize("test_case", [
    # (description, products_data, expected_cal, expected_prot, expected_fat, expected_carb)
    (
        "Простой: 1 продукт, 100г",
        [("Яблоко", 52, 0.3, 0.2, 14, 100)],
        52.0, 0.3, 0.2, 14.0
    ),
    (
        "Сложный: 3 продукта, разные количества",
        [
            ("Рис", 130, 2.7, 3, 28, 150),      # 1.5x: 195 ккал, 4.05 бел, 4.5 жир, 42 угл
            ("Курица", 165, 31, 3.6, 0, 120),   # 1.2x: 198 ккал, 37.2 бел, 4.32 жир, 0 угл
            ("Масло", 750, 0, 82, 1, 10),       # 0.1x: 75 ккал, 0 бел, 8.2 жир, 0.1 угл
        ],
        468.0,    # ✅ 130*1.5 + 165*1.2 + 750*0.1 = 195 + 198 + 75
        41.25,    # ✅ 2.7*1.5 + 31*1.2 + 0*0.1 = 4.05 + 37.2
        17.02,    # ✅ Исправлено: 3*1.5 + 3.6*1.2 + 82*0.1 = 4.5 + 4.32 + 8.2 = 17.02 (было 10.89)
        42.1      # ✅ 28*1.5 + 0*1.2 + 1*0.1 = 42 + 0.1
    ),
    (
        "Граничный: минимальные количества",
        [("Соль", 0, 0, 0, 0, 0.1)],
        0.0, 0.0, 0.0, 0.0
    ),
])
def test_nutrition_calculation_parametrized(db, create_product, test_case):
    """Параметризованный тест для комбинаций продуктов"""
    desc, products, exp_cal, exp_prot, exp_fat, exp_carb = test_case
    
    items = []
    for name, cal, prot, fat, carb, qty in products:
        p = create_product(name, calories=cal, proteins=prot, fats=fat, carbs=carb)
        items.append(RecipeProductItem(product_id=p.id, quantity=qty))
    
    calc_cal, calc_prot, calc_fat, calc_carb = calculate_nutrition(db, items)
    
    assert abs(calc_cal - exp_cal) < 0.1, f"{desc}: calories mismatch"
    assert abs(calc_prot - exp_prot) < 0.1, f"{desc}: proteins mismatch"
    assert abs(calc_fat - exp_fat) < 0.1, f"{desc}: fats mismatch"
    assert abs(calc_carb - exp_carb) < 0.1, f"{desc}: carbs mismatch"