# import pytest
# from unittest.mock import Mock, patch
# from main import calculate_nutrition, validate_bju_sum_100g, RecipeProductItem


# class TestCalculateNutrition:
#     @pytest.mark.equivalence
#     @pytest.mark.parametrize("cal,prot,fat,carb", [
#         (200.0, 15.0, 10.0, 30.0),
#         (150.0, 20.0, 5.0, 25.0),
#         (300.0, 0.0, 15.0, 40.0),
#     ])
#     def test_one_product_100g(self, cal, prot, fat, carb):
#         """Проверяет базовый сценарий расчёта КБЖУ для одного продукта при весе ровно 100 г.
#         """
#         mock_product = Mock()
#         mock_product.calories, mock_product.proteins = cal, prot
#         mock_product.fats, mock_product.carbs = fat, carb
        
#         with patch('main.SessionLocal') as mock_db:
#             mock_db.query.return_value.filter.return_value.first.return_value = mock_product
#             item = RecipeProductItem(product_id=1, quantity=100.0)
            
#             result = calculate_nutrition(mock_db, [item])
            
#             assert result == (cal, prot, fat, carb)
    


#     @pytest.mark.equivalence
#     @pytest.mark.parametrize("qty,expected_cal,expected_bju", [
#         (50.0, 100.0, 0.0),   # 50% от базовых значений
#         (200.0, 400.0, 0.0),  # 200% от базовых значений
#     ])
#     def test_scaling(self, qty, expected_cal, expected_bju):
#         """Проверяет корректность линейного масштабирования кбжу при изменении веса продукта.
#         """
#         mock_product = Mock()
#         mock_product.calories = 200.0
#         mock_product.proteins = mock_product.fats = mock_product.carbs = 0.0
        
#         with patch('main.SessionLocal') as mock_db:
#             mock_db.query.return_value.filter.return_value.first.return_value = mock_product
#             item = RecipeProductItem(product_id=1, quantity=qty)
            
#             result = calculate_nutrition(mock_db, [item])
            
#             assert result[0] == expected_cal
#             assert result[1] == expected_bju
#             assert result[2] == expected_bju
#             assert result[3] == expected_bju
    


#     @pytest.mark.equivalence
#     def test_multiple_products(self):
#         """Проверяет корректное суммирование кбжу при расчёте рецепта из нескольких ингредиентов.
#         """
#         def make_mock(cal, prot, fat, carb):
#             m = Mock()
#             m.calories, m.proteins, m.fats, m.carbs = cal, prot, fat, carb
#             return m
        
#         with patch('main.SessionLocal') as mock_db:
#             mock_db.query.return_value.filter.return_value.first.side_effect = [
#                 make_mock(100, 5, 3, 10),
#                 make_mock(200, 10, 8, 20)
#             ]
#             items = [
#                 RecipeProductItem(product_id=1, quantity=100.0),
#                 RecipeProductItem(product_id=2, quantity=100.0),
#             ]
            
#             result = calculate_nutrition(mock_db, items)
            
#             assert result == (300.0, 15.0, 11.0, 30.0)
    


#     @pytest.mark.boundary
#     @pytest.mark.parametrize("value", [
#         -0.1,    
#         0.0,      
#         0.01,    
#         99.99,    
#         100.0,    
#         100.1     
#     ])
#     def test_boundary_nutrients(self, value):
#         """Проверяет устойчивость расчёта при граничных значениях содержания бжу.
#         """
#         mock_product = Mock()
#         mock_product.calories = 100.0
#         mock_product.proteins = mock_product.fats = mock_product.carbs = value
        
#         with patch('main.SessionLocal') as mock_db:
#             mock_db.query.return_value.filter.return_value.first.return_value = mock_product
#             item = RecipeProductItem(product_id=1, quantity=100.0)
            
#             result = calculate_nutrition(mock_db, [item])
            
#             assert result[0] == mock_product.calories
#             assert result[1] == value
#             assert result[2] == value
#             assert result[3] == value



#     @pytest.mark.boundary
#     def test_very_small_quantity(self):
#         """Проверяет точность расчёта при маленьком весе и корректную работу с float.
#         """
#         mock_product = Mock()
#         mock_product.calories = 1000.0
#         mock_product.proteins, mock_product.fats, mock_product.carbs = 5.0, 3.0, 8.0
        
#         with patch('main.SessionLocal') as mock_db:
#             mock_db.query.return_value.filter.return_value.first.return_value = mock_product
#             item = RecipeProductItem(product_id=1, quantity=0.1)
            
#             result = calculate_nutrition(mock_db, [item])
            
#             assert result[0] == 1.0
#             assert result[1] == 0.01
#             assert result[2] == 0.0
#             assert result[3] == 0.01



# class TestValidateBjuSum100g:
#     @pytest.mark.parametrize("p,f,c,portion,expected", [
#         (10, 10, 10, 300, True),
#         (10, 10, 107, 300, True),
#         (30, 30, 40, 100, True),
#         (0, 0, 0, 100, True),
#         (100, 0, 0, 100, True),
#         (33.33, 33.33, 33.34, 100, True),
#         (33.34, 33.34, 33.34, 100, False),
#         (0, 0, 133, 100, False),
#         (10, 10, 10, 0, False),
#     ])
#     def test_bju_validation(self, p, f, c, portion, expected):
#         """Проверяет валидацию суммы бжу относительно заданной порции.
#         """
#         result = validate_bju_sum_100g(p, f, c, portion)
#         assert result == expected