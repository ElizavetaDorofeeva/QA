import { test, expect } from '@playwright/test';
import { makeUniqueName } from '../utils/test-data';

async function createTestProduct(
  page: any, 
  name: string, 
  category: string, 
  flags: string[] = []
) {
  await page.click('#open-p-form');
  await page.fill('#p-name', name);
  await page.fill('#p-cal', '100');
  await page.fill('#p-prot', '10');
  await page.fill('#p-fat', '5');
  await page.fill('#p-carb', '15');
  await page.selectOption('#p-cat-sel', category);
  await page.selectOption('#p-cook-sel', 'Готовый к употреблению');
  
  for (const flag of flags) {
    await page.check(`input[name="flag"][value="${flag}"]`);
  }
  
  await page.click('#p-form button[type="submit"]');
  await expect(page.locator('#p-modal')).toBeHidden({ timeout: 10000 });
}

async function ensureTestIngredientExists(page: any) {
  const productName = 'Ингр_Для_Поиска';
  const exists = await page.locator('#p-list').locator(`text="${productName}"`).isVisible().catch(() => false);
  
  if (!exists) {
    await page.click('[data-tab="products"]');
    await page.waitForSelector('#p-list');
    await page.click('#open-p-form');
    await page.fill('#p-name', productName);
    await page.fill('#p-cal', '50');
    await page.fill('#p-prot', '5');
    await page.fill('#p-fat', '2');
    await page.fill('#p-carb', '10');
    await page.selectOption('#p-cat-sel', 'Овощи');
    await page.selectOption('#p-cook-sel', 'Готовый к употреблению');
    await page.click('#p-form button[type="submit"]');
    await expect(page.locator('#p-list')).toContainText(productName, { timeout: 5000 });
    await page.click('[data-tab="recipes"]');
    await page.waitForSelector('#r-list');
  }
}

async function addSimpleIngredient(page: any, productName: string, quantity: number = 100) {
  const ingRow = page.locator('.ing-row').first();
  await expect(ingRow).toBeVisible({ timeout: 5000 });
  const productSelect = ingRow.locator('select.p-sel');
  await productSelect.waitFor({ state: 'attached', timeout: 10000 });
  await page.waitForTimeout(200);
  await productSelect.selectOption({ label: productName }).catch(async () => {
    const option = productSelect.locator(`option:has-text("${productName}")`).first();
    const value = await option.getAttribute('value');
    if (value) await productSelect.selectOption(value);
  });
  const quantityInput = ingRow.locator('input[type="number"]');
  await quantityInput.waitFor({ state: 'visible', timeout: 5000 });
  await quantityInput.clear();
  await quantityInput.fill(quantity.toString());
  await quantityInput.blur();
  await page.waitForTimeout(100);
}

async function createSimpleRecipe(page: any, nameWithMacro: string, portion: number = 200) {
  await ensureTestIngredientExists(page);
  await page.click('#open-r-form');
  await page.fill('#r-name', nameWithMacro);
  await page.fill('#r-portion', portion.toString());
  await addSimpleIngredient(page, 'Ингр_Для_Поиска', 100);
  await page.click('#r-form button[type="submit"]');
  await expect(page.locator('#r-modal')).toBeHidden({ timeout: 15000 });
  await page.waitForTimeout(500);
}

// Поиск продуктов

test.describe('Поиск продуктов', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.click('[data-tab="products"]');
    await page.waitForSelector('#p-list');
    await page.waitForTimeout(500);
  });
  
  test('Поиск по названию продукта (существующий)', async ({ page }) => {
    const searchProduct = makeUniqueName("Поиск_Тест");
    await createTestProduct(page, searchProduct, 'Овощи');
    await page.fill('#p-search', searchProduct);
    await page.waitForTimeout(500);
    await expect(page.locator('#p-list')).toContainText(searchProduct);
  });
  
  test('Поиск не даёт результатов (несуществующий продукт)', async ({ page }) => {
    await page.fill('#p-search', 'НЕ_СУЩЕСТВУЕТ_12345');
    await page.waitForTimeout(500);
    await expect(page.locator('#p-list')).toContainText('Ничего не найдено');
  });
});

// Фильтрация продуктов

test.describe('Фильтрация продуктов', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.click('[data-tab="products"]');
    await page.waitForSelector('#p-list');
    await page.waitForTimeout(500);
  });
  
  test('Фильтрация по категории', async ({ page }) => {
    await createTestProduct(page, makeUniqueName("Овощ_1"), 'Овощи');
    await createTestProduct(page, makeUniqueName("Мясо_1"), 'Мясной');
    await page.selectOption('#p-category', 'Овощи');
    await page.waitForTimeout(500);
    await expect(page.locator('#p-list')).toContainText('Овощ_');
    await expect(page.locator('#p-list')).not.toContainText('Мясо_');
  });
  
  test('Фильтрация по флагу Веган', async ({ page }) => {
    await createTestProduct(page, makeUniqueName("Веган_Продукт"), 'Овощи', ['Веган']);
    await createTestProduct(page, makeUniqueName("Обычный_Продукт"), 'Овощи', []);
    await page.check('input[name="p-flag-filter"][value="Веган"]');
    await page.waitForTimeout(500);
    await expect(page.locator('#p-list')).toContainText('Веган_');
    await expect(page.locator('#p-list')).not.toContainText('Обычный_');
  });
});

// Блюда

test.describe('Поиск и фильтрация рецептов', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.click('[data-tab="recipes"]');
    await page.waitForSelector('#r-list');
    await page.waitForTimeout(500);
  });
  
  test('Поиск рецепта по названию (с макросом)', async ({ page }) => {
    const recipeNameWithMacro = makeUniqueName("Поиск_Рецепт_!суп");
    const timestamp = recipeNameWithMacro.split('_').pop()!;
    const searchPrefix = "Поиск_Рецепт";
    await createSimpleRecipe(page, recipeNameWithMacro, 250);
    await page.fill('#r-search', searchPrefix);
    await page.waitForTimeout(500);
    await expect(page.locator('#r-list')).toContainText(timestamp);
    await expect(page.locator('#r-list')).toContainText('Суп');
  });
  
  test('Фильтрация рецептов по категории (через макрос)', async ({ page }) => {
    await createSimpleRecipe(page, makeUniqueName("Тест_Суп_!суп"), 300);
    await createSimpleRecipe(page, makeUniqueName("Тест_Салат_!салат"), 200);
    await page.selectOption('#r-category', 'Суп');
    await page.waitForTimeout(500);
    await expect(page.locator('#r-list')).toContainText('Тест_Суп');
    await expect(page.locator('#r-list')).not.toContainText('Тест_Салат');
  });
  
  test('Поиск рецепта не даёт результатов', async ({ page }) => {
    await page.fill('#r-search', 'НЕ_СУЩЕСТВУЕТ_РЕЦЕПТ_999');
    await page.waitForTimeout(500);
    await expect(page.locator('#r-list')).toContainText('Ничего не найдено');
  });
});