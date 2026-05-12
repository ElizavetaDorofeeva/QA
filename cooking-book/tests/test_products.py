import pytest


class TestProductCreation:

    """Тесты создания продукта"""
    
    VALID_PRODUCT = {
        "name": "Тестовый продукт",
        "calories": 100.0,
        "proteins": 10.0,
        "fats": 5.0,
        "carbs": 15.0,
        "category": "Овощи"
    }


    def test_create_product_success(self, api_client, cleanup_products):
        """
        Создание продукта валидного
        """
        resp = api_client.post("/products/", json=self.VALID_PRODUCT)
        assert resp.status_code == 201
        cleanup_products.append(resp.json()["id"])




    @pytest.mark.parametrize("name_length,expected_status", [
        (1, 422),   # ниже минимума
        (2, 201),   # минимум
    ])
    def test_create_product_name_boundaries(self, api_client, name_length, expected_status):
        """
        Анализ граничных значений длины названия продукта"
        """
        data = self.VALID_PRODUCT.copy()
        data["name"] = "A" * name_length
        resp = api_client.post("/products/", json=data)
        assert resp.status_code == expected_status




    @pytest.mark.parametrize("category,expected_status", [
        ("Овощи", 201),      # валидная категория
        ("Мясной", 201),     # валидная категория
        ("Неизвестная", 400),# не валидная категория
    ])
    def test_create_product_category_equivalence(self, api_client, category, expected_status):
        """
        Эквивалентное разбиение
        Проверка категории продукта
        """
        data = self.VALID_PRODUCT.copy()
        data["category"] = category
        resp = api_client.post("/products/", json=data)
        assert resp.status_code == expected_status




    @pytest.mark.parametrize("macro_sum,expected_status", [
        (100, 201),   # 100 - валидно
        (101, 400),   # больше 100 - не валидно
    ])
    def test_create_product_macro_sum_boundaries(self, api_client, macro_sum, expected_status):
        """
        Анализ граничных значений бжу
        """
        third = macro_sum / 3
        data = {
            "name": f"Тест_БЖУ_{macro_sum}",
            "calories": 900.0,
            "proteins": third, "fats": third, "carbs": third,
            "category": "Мясной"
        }
        resp = api_client.post("/products/", json=data)
        assert resp.status_code == expected_status


class TestProductOperations:

    """Тесты операций CRUD для продуктов."""
    

    @pytest.fixture(autouse=True)
    def setup(self, api_client, cleanup_products):
        """
        Создание продукта
        """
        resp = api_client.post("/products/", json={
            "name": "Тест_ДляОпераций",
            "calories": 100, "proteins": 10, "fats": 5, "carbs": 5,
            "category": "Овощи"
        })
        assert resp.status_code == 201
        self.prod_id = resp.json()["id"]
        cleanup_products.append(self.prod_id)




    def test_get_product(self, api_client):
        """
        Получение продукта
        """
        resp = api_client.get(f"/products/{self.prod_id}")
        assert resp.status_code == 200




    def test_delete_product(self, api_client):
        """
        Удаление продукта
        """
        resp = api_client.delete(f"/products/{self.prod_id}")
        assert resp.status_code == 200
        resp = api_client.get(f"/products/{self.prod_id}")
        assert resp.status_code == 404




    def test_update_product(self, api_client, cleanup_products):
        """
        Обновление продукта
        """
        resp = api_client.post("/products/", json={
            "name": "Old", "calories": 10, 
            "proteins": 1, "fats": 1, 
            "carbs": 1, "category": "Овощи"
        })
        prod_id = resp.json()["id"]
        cleanup_products.append(prod_id)
        
        resp = api_client.put(f"/products/{prod_id}", json={
            "name": "New", "calories": 20, 
            "proteins": 2, "fats": 2, "carbs": 2, 
            "category": "Овощи"
        })
        assert resp.status_code == 200
        assert resp.json()["calories"] == 20.0




    def test_delete_product_used_in_recipe(self, api_client, cleanup_products, cleanup_recipes):
        """
        Негативный тест: нельзя удалить продукт, который используется в рецепте.
        
        """
        resp = api_client.post("/products/", json={
            "name": "Защищённый_Продукт",
            "calories": 100, "proteins": 10, "fats": 5, "carbs": 5,
            "category": "Овощи"
        })
        assert resp.status_code == 201
        prod_id = resp.json()["id"]
        
        resp = api_client.post("/recipes/", json={
            "name": "Рецепт_С_Продуктом !салат",
            "portion_size": 200,
            "products": [{"product_id": prod_id, "quantity": 100}]
        })
        assert resp.status_code == 201
        cleanup_recipes.append(resp.json()["id"])
        
        resp = api_client.delete(f"/products/{prod_id}")
        assert resp.status_code == 400
        assert "Нельзя удалить" in resp.json()["detail"]
        
        resp = api_client.get(f"/products/{prod_id}")
        assert resp.status_code == 200
        
        cleanup_products.append(prod_id)




    def test_get_product_not_found(self, api_client):
        """
        Получение несуществующего продукта
        """
        resp = api_client.get("/products/99999")
        assert resp.status_code == 404
        assert resp.json()["detail"] == "Продукт не найден"




    def test_update_product_not_found(self, api_client):
        """
        Изменение несуществующего продукта
        """
        update_data = {
            "name": "Тестовый_продукт",
            "calories": 100.0,
            "proteins": 10.0,
            "fats": 5.0,
            "carbs": 15.0,
            "category": "Овощи"
        }
        resp = api_client.put("/products/99999", json=update_data)
        assert resp.status_code == 404




    def test_delete_product_not_found(self, api_client):
        """
        Удаление несуществующего продукта
        """
        resp = api_client.delete("/products/99999")
        assert resp.status_code == 404



    @pytest.mark.parametrize("search_query", [
        "Морковь",
        "морковь",
        "МОРКОВЬ",
        "овь" 
    ])
    def test_products_search_case_insensitive(self, api_client, cleanup_products, search_query):
        """
        Проверка регистронезависимого поиска и частичного совпадения.
        """
        product_name = "Морковь_Тест"
        resp = api_client.post("/products/", json={
            "name": product_name,
            "calories": 50, "proteins": 1, "fats": 1, "carbs": 1,
            "category": "Овощи"
        })
        assert resp.status_code == 201
        cleanup_products.append(resp.json()["id"])

        search_url = "/products/?search=" + search_query
        resp = api_client.get(search_url)
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["name"] == product_name