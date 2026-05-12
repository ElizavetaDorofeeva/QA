import { test, expect } from '@playwright/test';
import { 
  VALID_PRODUCT,
  PRODUCT_NAME_MIN_VALID,
  PRODUCT_NAME_TOO_SHORT,
  PRODUCT_CATEGORY_VEGETABLES,
  PRODUCT_CATEGORY_MEAT,
  PRODUCT_MACRO_VALID,
  PRODUCT_MACRO_INVALID,
  makeUniqueName 
} from '../utils/test-data';

test.beforeEach(async ({ page }) => {
  await page.goto('/');
  await page.click('[data-tab="products"]');
  await page.waitForSelector('#p-list', { state: 'visible' });
  await page.waitForSelector('#p-cook-sel option:not([value=""])', { state: 'attached' });
});

// Создание валидного продукта

test('Создание продукта: валидные данные', async ({ page }) => {
  const name = makeUniqueName("UI_Продукт");
  await page.click('#open-p-form');
  await page.fill('#p-name', name);
  await page.fill('#p-cal', VALID_PRODUCT.calories.toString());
  await page.fill('#p-prot', VALID_PRODUCT.proteins.toString());
  await page.fill('#p-fat', VALID_PRODUCT.fats.toString());
  await page.fill('#p-carb', VALID_PRODUCT.carbs.toString());
  await page.selectOption('#p-cat-sel', VALID_PRODUCT.category);
  await page.selectOption('#p-cook-sel', 'Готовый к употреблению');
  await page.click('#p-form button[type="submit"]');
  await expect(page.locator('#p-modal')).toBeHidden();
  await expect(page.locator('#p-list')).toContainText(name);
});





// Анализ граничных значений длинны названия

test('Создание продукта: имя = 2 символа - валидно', async ({ page }) => {
  await page.click('#open-p-form');
  await page.fill('#p-name', PRODUCT_NAME_MIN_VALID);
  await page.fill('#p-cal', '100');
  await page.fill('#p-prot', '10');
  await page.fill('#p-fat', '5');
  await page.fill('#p-carb', '15');
  await page.selectOption('#p-cat-sel', PRODUCT_CATEGORY_VEGETABLES);
  await page.selectOption('#p-cook-sel', 'Готовый к употреблению');
  await page.click('#p-form button[type="submit"]');
  await expect(page.locator('#p-modal')).toBeHidden();
  await expect(page.locator('#p-list')).toContainText(PRODUCT_NAME_MIN_VALID);
});


test('Создание продукта: имя = 1 символ - не валидно', async ({ page }) => {
  await page.click('#open-p-form');
  await page.fill('#p-name', PRODUCT_NAME_TOO_SHORT);
  await page.fill('#p-cal', '100');
  await page.fill('#p-prot', '10');
  await page.fill('#p-fat', '5');
  await page.fill('#p-carb', '15');
  await page.selectOption('#p-cat-sel', PRODUCT_CATEGORY_VEGETABLES);
  await page.selectOption('#p-cook-sel', 'Готовый к употреблению');
  await page.click('#p-form button[type="submit"]');
  await expect(page.locator('#p-modal')).toBeVisible();
});








// Создание продуктов с разными категориями

test('Создание продукта: категория "Овощи"', async ({ page }) => {
  await page.click('#open-p-form');
  await page.fill('#p-name', makeUniqueName("Категория_Тест"));
  await page.fill('#p-cal', '100');
  await page.fill('#p-prot', '10');
  await page.fill('#p-fat', '5');
  await page.fill('#p-carb', '15');
  await page.selectOption('#p-cat-sel', PRODUCT_CATEGORY_VEGETABLES);
  await page.selectOption('#p-cook-sel', 'Готовый к употреблению');
  await page.click('#p-form button[type="submit"]');
  await expect(page.locator('#p-modal')).toBeHidden();
});

test('Создание продукта: категория "Мясной"', async ({ page }) => {
  await page.click('#open-p-form');
  await page.fill('#p-name', makeUniqueName("Категория_Тест"));
  await page.fill('#p-cal', '100');
  await page.fill('#p-prot', '10');
  await page.fill('#p-fat', '5');
  await page.fill('#p-carb', '15');
  await page.selectOption('#p-cat-sel', PRODUCT_CATEGORY_MEAT);
  await page.selectOption('#p-cook-sel', 'Готовый к употреблению');
  await page.click('#p-form button[type="submit"]');
  await expect(page.locator('#p-modal')).toBeHidden();
});





// Анализ граничных значений БЖу

test('Создание продукта: сумма БЖУ = 100 валидно', async ({ page }) => {
  await page.click('#open-p-form');
  await page.fill('#p-name', makeUniqueName("БЖУ_Тест"));
  await page.fill('#p-cal', '100');
  await page.fill('#p-prot', PRODUCT_MACRO_VALID.proteins.toString());
  await page.fill('#p-fat', PRODUCT_MACRO_VALID.fats.toString());
  await page.fill('#p-carb', PRODUCT_MACRO_VALID.carbs.toString());
  await page.selectOption('#p-cat-sel', PRODUCT_CATEGORY_VEGETABLES);
  await page.selectOption('#p-cook-sel', 'Готовый к употреблению');
  await page.click('#p-form button[type="submit"]');
  await expect(page.locator('#p-modal')).toBeHidden();
});

test('Создание продукта: сумма БЖУ = 101 не валидно', async ({ page }) => {
  await page.click('#open-p-form');
  await page.fill('#p-name', makeUniqueName("БЖУ_Тест"));
  await page.fill('#p-cal', '100');
  await page.fill('#p-prot', PRODUCT_MACRO_INVALID.proteins.toString());
  await page.fill('#p-fat', PRODUCT_MACRO_INVALID.fats.toString());
  await page.fill('#p-carb', PRODUCT_MACRO_INVALID.carbs.toString());
  await page.selectOption('#p-cat-sel', PRODUCT_CATEGORY_VEGETABLES);
  await page.selectOption('#p-cook-sel', 'Готовый к употреблению');
  await page.click('#p-form button[type="submit"]');
  await expect(page.locator('#p-modal')).toBeVisible();
});






// Чтение продукта

test('Чтение продукта: просмотр деталей', async ({ page }) => {
  const name = makeUniqueName("CRUD_Read");
  await page.click('#open-p-form');
  await page.fill('#p-name', name);
  await page.fill('#p-cal', '100');
  await page.fill('#p-prot', '10');
  await page.fill('#p-fat', '5');
  await page.fill('#p-carb', '15');
  await page.selectOption('#p-cat-sel', PRODUCT_CATEGORY_VEGETABLES);
  await page.selectOption('#p-cook-sel', 'Готовый к употреблению');
  await page.click('#p-form button[type="submit"]');
  
  const productCard = page.locator('#p-list').locator(`.card:has-text("${name}")`);
  await productCard.locator('.btn-sm:first-child').click();
  await expect(page.locator('#p-detail')).toBeVisible();
  await expect(page.locator('#d-p-name')).toHaveText(name);
  await page.click('#p-detail .close');
});






// Редактирование продукта

test('Редактирование продукта: изменение калорий', async ({ page }) => {
  const name = makeUniqueName("CRUD_Update");
  await page.click('#open-p-form');
  await page.fill('#p-name', name);
  await page.fill('#p-cal', '100');
  await page.fill('#p-prot', '10');
  await page.fill('#p-fat', '5');
  await page.fill('#p-carb', '15');
  await page.selectOption('#p-cat-sel', PRODUCT_CATEGORY_VEGETABLES);
  await page.selectOption('#p-cook-sel', 'Готовый к употреблению');
  await page.click('#p-form button[type="submit"]');
  
  const productCard = page.locator('#p-list').locator(`.card:has-text("${name}")`);
  await productCard.locator('.btn-sec').click();
  await expect(page.locator('#p-modal')).toBeVisible();
  await page.fill('#p-cal', '200');
  await page.click('#p-form button[type="submit"]');
  await expect(page.locator('#p-list')).toContainText('200 ккал');
});





// Удаление продукта

test('Удаление продукта', async ({ page }) => {
  const name = makeUniqueName("CRUD_Delete");
  await page.click('#open-p-form');
  await page.fill('#p-name', name);
  await page.fill('#p-cal', '100');
  await page.fill('#p-prot', '10');
  await page.fill('#p-fat', '5');
  await page.fill('#p-carb', '15');
  await page.selectOption('#p-cat-sel', PRODUCT_CATEGORY_VEGETABLES);
  await page.selectOption('#p-cook-sel', 'Готовый к употреблению');
  await page.click('#p-form button[type="submit"]');
  
  page.on('dialog', dialog => dialog.accept());
  const productCard = page.locator('#p-list').locator(`.card:has-text("${name}")`);
  await productCard.locator('.btn-danger').click();
  await expect(page.locator('#p-list')).not.toContainText(name);
});