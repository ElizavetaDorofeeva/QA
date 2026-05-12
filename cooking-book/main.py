"""
Книга рецептов — полноценный REST API сервер
Технологии: FastAPI + SQLAlchemy + SQLite
Соответствует всем требованиям ТЗ
"""

from fastapi import FastAPI, HTTPException, Depends, Query
from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import List, Optional
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, JSON, func
from sqlalchemy.orm import sessionmaker, declarative_base, relationship, Session
from datetime import datetime
import re
from fastapi.middleware.cors import CORSMiddleware

# ==========================================
# 1. НАСТРОЙКА БАЗЫ ДАННЫХ (SQLite)
# ==========================================
SQLALCHEMY_DATABASE_URL = "sqlite:///./recipes.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ==========================================
# 2. МОДЕЛИ БАЗЫ ДАННЫХ
# ==========================================

class ProductDB(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    photos = Column(JSON, default=[])
    calories = Column(Float, nullable=False)
    proteins = Column(Float, nullable=False)
    fats = Column(Float, nullable=False)
    carbs = Column(Float, nullable=False)
    composition_text = Column(String, nullable=True)
    category = Column(String, nullable=False)
    cooking_needed = Column(String, default="Готовый к употреблению")
    flags = Column(JSON, default=[])
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, onupdate=datetime.utcnow)
    recipes = relationship("RecipeProductDB", back_populates="product", cascade="all, delete-orphan")


class RecipeDB(Base):
    __tablename__ = "recipes"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    photos = Column(JSON, default=[])
    calories = Column(Float, nullable=False)
    proteins = Column(Float, nullable=False)
    fats = Column(Float, nullable=False)
    carbs = Column(Float, nullable=False)
    portion_size = Column(Float, nullable=False)
    category = Column(String, nullable=False)
    flags = Column(JSON, default=[])
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, onupdate=datetime.utcnow)
    products = relationship("RecipeProductDB", back_populates="recipe", cascade="all, delete-orphan")


class RecipeProductDB(Base):
    __tablename__ = "recipe_products"
    recipe_id = Column(Integer, ForeignKey("recipes.id"), primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"), primary_key=True)
    quantity = Column(Float, nullable=False)
    recipe = relationship("RecipeDB", back_populates="products")
    product = relationship("ProductDB", back_populates="recipes")


Base.metadata.create_all(bind=engine)


# ==========================================
# 3. PYDANTIC СХЕМЫ
# ==========================================

class ProductCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    photos: List[str] = Field(default_factory=list)
    calories: float = Field(..., ge=0)
    proteins: float = Field(..., ge=0, le=100)
    fats: float = Field(..., ge=0, le=100)
    carbs: float = Field(..., ge=0, le=100)
    composition_text: Optional[str] = None
    category: str
    cooking_needed: str = "Готовый к употреблению"
    flags: List[str] = Field(default_factory=list)
    
    @field_validator('photos')
    @classmethod
    def validate_photos(cls, v: List[str]) -> List[str]:
        if len(v) > 5: 
            raise ValueError('Количество фотографий должно быть <= 5')
        return v
    
    @field_validator('flags')
    @classmethod
    def validate_flags_values(cls, v: List[str]) -> List[str]:
        allowed = {"Веган", "Без глютена", "Без сахара"}
        for flag in v:
            if flag not in allowed: 
                raise ValueError(f'Недопустимый флаг: {flag}')
        return sorted(list(set(v)))


class ProductResponse(ProductCreate):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class RecipeProductItem(BaseModel):
    product_id: int
    quantity: float = Field(..., gt=0)


class RecipeCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    photos: List[str] = Field(default_factory=list)
    calories: Optional[float] = Field(None, ge=0)
    proteins: Optional[float] = Field(None, ge=0, le=100)
    fats: Optional[float] = Field(None, ge=0, le=100)
    carbs: Optional[float] = Field(None, ge=0, le=100)
    portion_size: float = Field(..., gt=0)
    category: Optional[str] = None
    flags: List[str] = Field(default_factory=list)
    products: List[RecipeProductItem] = Field(..., min_length=1)
    
    @field_validator('photos')
    @classmethod
    def validate_photos(cls, v: List[str]) -> List[str]:
        if len(v) > 5: raise ValueError('Максимум 5 фотографий')
        return v
    
    @field_validator('flags')
    @classmethod
    def validate_flags_values(cls, v: List[str]) -> List[str]:
        allowed = {"Веган", "Без глютена", "Без сахара"}
        for flag in v:
            if flag not in allowed: 
                raise ValueError(f'Недопустимый флаг: {flag}')
        # 🔥 Удаляем дубликаты + сортируем для консистентности
        return sorted(list(set(v)))


class RecipeResponse(BaseModel):
    id: int
    name: str
    photos: List[str] = Field(default_factory=list)
    calories: float
    proteins: float
    fats: float
    carbs: float
    portion_size: float
    category: str
    flags: List[str]
    products: List[RecipeProductItem]
    created_at: datetime
    updated_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 4. ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ==========================================

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()


MACRO_MAP = {
    "!десерт": "Десерт", "!первое": "Первое", "!второе": "Второе",
    "!напиток": "Напиток", "!салат": "Салат", "!суп": "Суп", "!перекус": "Перекус"
}
VALID_PRODUCT_CATEGORIES = {"Замороженный", "Мясной", "Овощи", "Зелень", "Специи", "Крупы", "Консервы", "Жидкость", "Сладости"}
VALID_RECIPE_CATEGORIES = {"Десерт", "Первое", "Второе", "Напиток", "Салат", "Суп", "Перекус"}


def process_recipe_name(name: str, explicit_category: Optional[str]) -> tuple[str, str]:
    detected_category = None
    clean_name = name
    pattern = r'(!десерт|!первое|!второе|!напиток|!салат|!суп|!перекус)'
    match = re.search(pattern, name, re.IGNORECASE)
    if match:
        macro_key = match.group(1).lower()
        if macro_key in MACRO_MAP:
            detected_category = MACRO_MAP[macro_key]
            clean_name = re.sub(r'\s+', ' ', name.replace(match.group(1), "").strip())
    final_category = explicit_category if explicit_category else detected_category
    if not final_category:
        raise HTTPException(status_code=400, detail="Категория обязательна")
    if final_category not in VALID_RECIPE_CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Недопустимая категория: {final_category}")
    return clean_name, final_category


def calculate_nutrition(db: Session, products_data: List[RecipeProductItem]) -> tuple[float, float, float, float]:
    total_cal = total_prot = total_fat = total_carb = 0.0
    for item in products_data:
        product = db.query(ProductDB).filter(ProductDB.id == item.product_id).first()
        if not product:
            raise HTTPException(status_code=404, detail=f"Продукт {item.product_id} не найден")
        factor = item.quantity / 100.0
        total_cal += product.calories * factor
        total_prot += product.proteins * factor
        total_fat += product.fats * factor
        total_carb += product.carbs * factor
    return round(total_cal, 2), round(total_prot, 2), round(total_fat, 2), round(total_carb, 2)


def validate_recipe_flags(db: Session, product_ids: List[int], requested_flags: List[str]) -> tuple[List[str], List[str]]:
    """
    Если requested_flags пустой — просто возвращаем [] (пользователь хочет снять все флаги).
    Если есть запрошенные флаги — проверяем, что все продукты их поддерживают.
    """
    # 🔥 Если пользователь снял все галочки — просто возвращаем пустой список, без ошибок
    if not requested_flags:
        return [], []
    
    if not product_ids:
        return [], ["Нельзя применить флаги: в рецепте нет продуктов"]
    
    # Удаляем дубликаты из запроса
    requested_flags = list(set(requested_flags))
    
    products = db.query(ProductDB).filter(ProductDB.id.in_(product_ids)).all()
    if len(products) != len(set(product_ids)):
        return [], ["Не все продукты найдены в базе"]
    
    allowed = []
    errors = []
    
    for flag in requested_flags:
        # Проверяем, есть ли продукты БЕЗ этого флага
        products_without_flag = [p.name for p in products if flag not in (p.flags or [])]
        
        if products_without_flag:
            errors.append(f"Флаг '{flag}' не может быть применен: продукты без этого флага — {', '.join(products_without_flag)}")
        else:
            allowed.append(flag)
    
    # Возвращаем отсортированный список без дублей
    return sorted(list(set(allowed))), errors

def validate_bju_sum_100g(proteins: float, fats: float, carbs: float, portion_size: float) -> bool:
    if portion_size <= 0: return False
    return ((proteins + fats + carbs) / portion_size * 100) <= 100.01

app = FastAPI(title="Книга рецептов", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.get("/")
def read_root():
    return {"message": "Сервер работает! Откройте /docs"}


# ===== ПРОДУКТЫ =====
@app.post("/products/", response_model=ProductResponse, status_code=201)
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    if product.proteins + product.fats + product.carbs > 100:
        raise HTTPException(status_code=400, detail="Сумма БЖУ > 100 г на 100 г")
    if product.category not in VALID_PRODUCT_CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Недопустимая категория: {product.category}")
    db_product = ProductDB(**product.model_dump())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product

@app.get("/products/", response_model=List[ProductResponse])
def get_products(
    category: Optional[str] = Query(None),
    cooking_needed: Optional[str] = Query(None),
    flags: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    sort: Optional[str] = Query(None),
    order: str = Query("asc"),
    db: Session = Depends(get_db)
):
    query = db.query(ProductDB)
    
    if category: 
        query = query.filter(ProductDB.category == category)
    if cooking_needed: 
        query = query.filter(ProductDB.cooking_needed == cooking_needed)
    
    # 🔥 Поиск по флагам (Python-фильтрация)
    all_products = query.all()
    
    if flags:
        flag_list = [f.strip() for f in flags.split(",") if f.strip()]
        filtered = []
        for product in all_products:
            product_flags = product.flags or []
            if all(flag in product_flags for flag in flag_list):
                filtered.append(product)
        all_products = filtered
    
    # 🔥 Поиск по названию (Python-фильтрация для кириллицы)
    if search:
        search_term = search.strip().lower()
        all_products = [p for p in all_products if search_term in p.name.lower()]
    
    # 🔥 Сортировка (Python-сортировка)
    if sort and sort in ["name", "calories", "proteins", "fats", "carbs"]:
        reverse = (order == "desc")
        all_products.sort(
            key=lambda x: (getattr(x, sort) is None, getattr(x, sort) if getattr(x, sort) is not None else ""), 
            reverse=reverse
        )
    
    print(f"🔍 Products: search={search}, flags={flags}, found={len(all_products)}")
    return all_products

@app.get("/products/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(ProductDB).filter(ProductDB.id == product_id).first()
    if not product: raise HTTPException(status_code=404, detail="Продукт не найден")
    return product


@app.put("/products/{product_id}", response_model=ProductResponse)
def update_product(product_id: int, product: ProductCreate, db: Session = Depends(get_db)):
    if product.proteins + product.fats + product.carbs > 100:
        raise HTTPException(status_code=400, detail="Сумма БЖУ > 100 г на 100 г")
    if product.category not in VALID_PRODUCT_CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Недопустимая категория: {product.category}")
    db_product = db.query(ProductDB).filter(ProductDB.id == product_id).first()
    if not db_product: raise HTTPException(status_code=404, detail="Продукт не найден")
    for field, value in product.model_dump(exclude_unset=True).items():
        setattr(db_product, field, value)
    db_product.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_product)
    return db_product


@app.delete("/products/{product_id}")
def delete_product(product_id: int, db: Session = Depends(get_db)):
    usage = db.query(RecipeProductDB).filter(RecipeProductDB.product_id == product_id).all()
    if usage:
        recipe_ids = [u.recipe_id for u in usage]
        recipes = db.query(RecipeDB).filter(RecipeDB.id.in_(recipe_ids)).all()
        raise HTTPException(status_code=400, detail=f"Нельзя удалить: используется в {[r.name for r in recipes]}")
    db_product = db.query(ProductDB).filter(ProductDB.id == product_id).first()
    if not db_product: raise HTTPException(status_code=404, detail="Продукт не найден")
    db.delete(db_product)
    db.commit()
    return {"message": "Продукт удалён"}


# ===== БЛЮДА =====
@app.post("/recipes/", response_model=RecipeResponse, status_code=201)
def create_recipe(recipe: RecipeCreate, db: Session = Depends(get_db)):
    clean_name, final_category = process_recipe_name(recipe.name, recipe.category)
    calc_cal, calc_prot, calc_fat, calc_carb = calculate_nutrition(db, recipe.products)
    final_cal = recipe.calories if recipe.calories is not None else calc_cal
    final_prot = recipe.proteins if recipe.proteins is not None else calc_prot
    final_fat = recipe.fats if recipe.fats is not None else calc_fat
    final_carb = recipe.carbs if recipe.carbs is not None else calc_carb

    print(f"🔍 [DEBUG] portion_size={recipe.portion_size}")
    print(f"🔍 [DEBUG] final_prot={final_prot}, final_fat={final_fat}, final_carb={final_carb}")
    print(f"🔍 [DEBUG] БЖУ сумма на 100г: {(final_prot + final_fat + final_carb) / recipe.portion_size * 100}")

    if not validate_bju_sum_100g(final_prot, final_fat, final_carb, recipe.portion_size):
        raise HTTPException(status_code=400, detail="Сумма БЖУ на 100 г > 100")
    
    product_ids = [p.product_id for p in recipe.products]
    final_flags, flag_errors = validate_recipe_flags(db, product_ids, recipe.flags)
    
    if flag_errors:
        raise HTTPException(status_code=400, detail="; ".join(flag_errors))
    
    db_recipe = RecipeDB(
        name=clean_name, 
        photos=recipe.photos, 
        calories=final_cal, 
        proteins=final_prot,
        fats=final_fat, 
        carbs=final_carb, 
        portion_size=recipe.portion_size,
        category=final_category, 
        flags=final_flags  # 🔥 Сохраняем ТОЛЬКО валидные флаги из запроса
    )
    db.add(db_recipe)
    db.commit()
    db.refresh(db_recipe)
    for item in recipe.products:
        db.add(RecipeProductDB(recipe_id=db_recipe.id, product_id=item.product_id, quantity=item.quantity))
    db.commit()
    return RecipeResponse(
        id=db_recipe.id,
        name=db_recipe.name,
        photos=db_recipe.photos or [],
        calories=db_recipe.calories,
        proteins=db_recipe.proteins,
        fats=db_recipe.fats,
        carbs=db_recipe.carbs,
        portion_size=db_recipe.portion_size,
        category=db_recipe.category,
        flags=db_recipe.flags or [],
        products=recipe.products,
        created_at=db_recipe.created_at,
        updated_at=db_recipe.updated_at
    )


@app.get("/recipes/", response_model=List[RecipeResponse])
def get_recipes(
    category: Optional[str] = Query(None),
    flags: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    sort: Optional[str] = Query(None),
    order: str = Query("asc"),
    db: Session = Depends(get_db)
):
    query = db.query(RecipeDB)
    
    if category: 
        query = query.filter(RecipeDB.category == category)
    
    # 🔥 Получаем все результаты
    all_recipes = query.all()
    
    # 🔥 Фильтрация по флагам
    if flags:
        flag_list = [f.strip() for f in flags.split(",") if f.strip()]
        filtered = []
        for recipe in all_recipes:
            recipe_flags = recipe.flags or []
            if all(flag in recipe_flags for flag in flag_list):
                filtered.append(recipe)
        all_recipes = filtered
    
    # 🔥 Поиск по названию (Python для кириллицы)
    if search:
        search_term = search.strip().lower()
        all_recipes = [r for r in all_recipes if search_term in r.name.lower()]
    
    # 🔥 Сортировка
    # 🔥 Сортировка (исправленная версия)
    if sort and sort in ["name", "calories", "proteins", "fats", "carbs", "portion_size"]:
        reverse = (order == "desc")
        
        def make_key(field: str):
            """Возвращает ключ сортировки, безопасный для любых значений"""
            def key_func(item):
                val = getattr(item, field)
                # Для строк: пустая строка, для чисел: -бесконечность (уходит в конец)
                fallback = "" if field == "name" else float('-inf')
                # Кортеж: сначала сортируем по наличию значения, потом по значению
                return (val is None, val if val is not None else fallback)
            return key_func
        
        all_recipes.sort(key=make_key(sort), reverse=reverse)
    
    # 🔥 Формируем ответ
    result = []
    for r in all_recipes:
        products = db.query(RecipeProductDB).filter(RecipeProductDB.recipe_id == r.id).all()
        result.append(RecipeResponse(
            id=r.id, name=r.name, photos=r.photos or [], calories=r.calories,
            proteins=r.proteins, fats=r.fats, carbs=r.carbs, portion_size=r.portion_size,
            category=r.category, flags=r.flags or [],
            products=[RecipeProductItem(product_id=p.product_id, quantity=p.quantity) for p in products],
            created_at=r.created_at, updated_at=r.updated_at
        ))
    
    print(f"🔍 Recipes: search={search}, found={len(result)}")
    return result

@app.get("/recipes/{recipe_id}", response_model=RecipeResponse)
def get_recipe(recipe_id: int, db: Session = Depends(get_db)):
    recipe = db.query(RecipeDB).filter(RecipeDB.id == recipe_id).first()
    if not recipe: raise HTTPException(status_code=404, detail="Блюдо не найдено")
    products = db.query(RecipeProductDB).filter(RecipeProductDB.recipe_id == recipe_id).all()
    return RecipeResponse(
        id=recipe.id, name=recipe.name, photos=recipe.photos or [], calories=recipe.calories,
        proteins=recipe.proteins, fats=recipe.fats, carbs=recipe.carbs, portion_size=recipe.portion_size,
        category=recipe.category, flags=recipe.flags or [],
        products=[RecipeProductItem(product_id=p.product_id, quantity=p.quantity) for p in products],
        created_at=recipe.created_at, updated_at=recipe.updated_at
    )


@app.put("/recipes/{recipe_id}", response_model=RecipeResponse)
def update_recipe(recipe_id: int, recipe: RecipeCreate, db: Session = Depends(get_db)):
    db_recipe = db.query(RecipeDB).filter(RecipeDB.id == recipe_id).first()
    if not db_recipe: 
        raise HTTPException(status_code=404, detail="Блюдо не найдено")
    
    clean_name, final_category = process_recipe_name(recipe.name, recipe.category)
    calc_cal, calc_prot, calc_fat, calc_carb = calculate_nutrition(db, recipe.products)
    final_cal = recipe.calories if recipe.calories is not None else calc_cal
    final_prot = recipe.proteins if recipe.proteins is not None else calc_prot
    final_fat = recipe.fats if recipe.fats is not None else calc_fat
    final_carb = recipe.carbs if recipe.carbs is not None else calc_carb
    if not validate_bju_sum_100g(final_prot, final_fat, final_carb, recipe.portion_size):
        raise HTTPException(status_code=400, detail="Сумма БЖУ на 100 г > 100")
    
    product_ids = [p.product_id for p in recipe.products]
    final_flags, flag_errors = validate_recipe_flags(db, product_ids, recipe.flags)
    
    if flag_errors:
        raise HTTPException(status_code=400, detail="; ".join(flag_errors))
    
    # 🔥 Обновляем ВСЕ поля, включая flags
    db_recipe.name = clean_name
    db_recipe.photos = recipe.photos
    db_recipe.calories = final_cal
    db_recipe.proteins = final_prot
    db_recipe.fats = final_fat
    db_recipe.carbs = final_carb
    db_recipe.portion_size = recipe.portion_size
    db_recipe.category = final_category
    db_recipe.flags = final_flags  # 🔥 ПЕРЕЗАПИСЫВАЕМ флаги (даже если пустой список)
    db_recipe.updated_at = datetime.utcnow()
    
    db.query(RecipeProductDB).filter(RecipeProductDB.recipe_id == recipe_id).delete()
    for item in recipe.products:
        db.add(RecipeProductDB(recipe_id=recipe_id, product_id=item.product_id, quantity=item.quantity))
    db.commit()
    db.refresh(db_recipe)
    return RecipeResponse(
        id=db_recipe.id,
        name=db_recipe.name,
        photos=db_recipe.photos or [],
        calories=db_recipe.calories,
        proteins=db_recipe.proteins,
        fats=db_recipe.fats,
        carbs=db_recipe.carbs,
        portion_size=db_recipe.portion_size,
        category=db_recipe.category,
        flags=db_recipe.flags or [],
        products=recipe.products,
        created_at=db_recipe.created_at,
        updated_at=db_recipe.updated_at
    )
@app.delete("/recipes/{recipe_id}")
def delete_recipe(recipe_id: int, db: Session = Depends(get_db)):
    db_recipe = db.query(RecipeDB).filter(RecipeDB.id == recipe_id).first()
    if not db_recipe: raise HTTPException(status_code=404, detail="Блюдо не найдено")
    db.delete(db_recipe)
    db.commit()
    return {"message": "Блюдо удалено"}