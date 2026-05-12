import pytest


class TestRecipeCreation:


    """Тесты создания рецепта """
    

    @pytest.fixture(autouse=True)
    def setup_product(self, api_client, cleanup_products):

        """Создание базового продукта"""

        resp = api_client.post("/products/", json={
            "name": "Рецепт_Ингредиент",
            "calories": 100.0, "proteins": 20.0, "fats": 10.0, "carbs": 15.0,
            "category": "Овощи"
        })
        assert resp.status_code == 201
        self.prod_id = resp.json()["id"]
        cleanup_products.append(self.prod_id)



    def test_create_recipe_success(self, api_client, cleanup_recipes):
        """
        Создание рецепта с макросом в названии.
        
        """
        resp = api_client.post("/recipes/", json={
            "name": "Успех_Суп !суп",
            "portion_size": 250.0,
            "products": [{"product_id": self.prod_id, "quantity": 100}]
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["category"] == "Суп"
        cleanup_recipes.append(data["id"])



    def test_create_recipe_no_category(self, api_client):
        """
        Негативный тест: нет категории и нет макроса → ошибка 400.
        """
        resp = api_client.post("/recipes/", json={
            "name": "НетКатегории_Блюдо",
            "portion_size": 250.0,
            "products": [{"product_id": self.prod_id, "quantity": 100}]
        })
        assert resp.status_code == 400




    def test_create_recipe_empty_products(self, api_client):
        """
        Негативный тест: пустой список продуктов → ошибка 422.
        """
        resp = api_client.post("/recipes/", json={
            "name": "Пусто_Салат !салат",
            "portion_size": 100.0,
            "products": []
        })
        assert resp.status_code == 422




    @pytest.mark.parametrize("quantity,expected_status", [
        (222, 201),   # 99.9  — валидно
        (223, 400),   # 100.1 — не валидно
    ])
    def test_create_recipe_bju_overflow(self, api_client, quantity, expected_status):
        """
        Проверка границы концентрации БЖУ <= 100% на 100 г порции.
        """
        resp = api_client.post("/recipes/", json={
            "name": f"Тест_БЖУ_{quantity} !суп",
            "portion_size": 100.0,
            "products": [{"product_id": self.prod_id, "quantity": quantity}]
        })
        assert resp.status_code == expected_status



class TestRecipeOperations:


    """Тесты операций CRUD для рецептов."""
    

    @pytest.fixture(autouse=True)
    def setup(self, api_client, cleanup_products, cleanup_recipes):
        
        """Создание продукта и рецепта."""

        resp = api_client.post("/products/", json={
            "name": "Операции_Ингр", 
            "calories": 50, "proteins": 5, "fats": 2, "carbs": 8, 
            "category": "Овощи"
        })
        assert resp.status_code == 201
        self.prod_id = resp.json()["id"]
        cleanup_products.append(self.prod_id)
        
        resp = api_client.post("/recipes/", json={
            "name": "Операции_Тест !салат",
            "portion_size": 200,
            "products": [{"product_id": self.prod_id, "quantity": 100}]
        })
        assert resp.status_code == 201, f"Setup failed: {resp.text}"
        self.rec_id = resp.json()["id"]
        cleanup_recipes.append(self.rec_id)




    def test_get_recipe(self, api_client):

        """Получение рецепта с продуктами."""

        resp = api_client.get(f"/recipes/{self.rec_id}")
        assert resp.status_code == 200
        assert len(resp.json()["products"]) == 1





    def test_delete_recipe(self, api_client):

        """Удаление рецепта."""

        resp = api_client.delete(f"/recipes/{self.rec_id}")
        assert resp.status_code == 200
        resp = api_client.get(f"/recipes/{self.rec_id}")
        assert resp.status_code == 404




    def test_update_recipe(self, api_client):

        """Обновление рецепта."""
        
        resp = api_client.put(f"/recipes/{self.rec_id}", json={
            "name": "Обновление !салат",
            "portion_size": 250,
            "products": [{"product_id": self.prod_id, "quantity": 150}]
        })
        assert resp.status_code == 200
        assert resp.json()["name"] == "Обновление"




    def test_recipes_flag_validation(self, api_client, cleanup_products):

        """
        Тест валидации флагов: флаг допустим, только если все продукты его поддерживают.
        """

        resp = api_client.post("/products/", json={
            "name": "Флаги_Vegan", 
            "calories": 50, "proteins": 5, "fats": 2, "carbs": 8, 
            "category": "Овощи", "flags": ["Веган"]
        })
        flag_prod_id = resp.json()["id"]
        cleanup_products.append(flag_prod_id)
        

        resp = api_client.post("/recipes/", json={
            "name": "Флаги_Тест1 !салат",
            "portion_size": 200,
            "products": [{"product_id": flag_prod_id, "quantity": 100}],
            "flags": ["Веган"]
        })
        assert resp.status_code == 201
        
        resp = api_client.post("/recipes/", json={
            "name": "Флаги_Тест2 !салат",
            "portion_size": 200,
            "products": [{"product_id": flag_prod_id, "quantity": 100}],
            "flags": ["Без глютена"]
        })
        assert resp.status_code == 400