import { test, expect } from '@playwright/test';
import { 
  RECIPE_PORTION_VALID_1,
  RECIPE_PORTION_VALID_2,
  RECIPE_PORTION_INVALID,
  RECIPE_MACRO_SOUP,
  RECIPE_MACRO_SALAD,
  makeUniqueName 
} from '../utils/test-data';

test.beforeAll(async () => {
  console.log(' ');
});

test.beforeEach(async ({ page }) => {
  await page.goto('/');
  await page.click('[data-tab="recipes"]');
  await page.waitForSelector('#r-list', { state: 'visible' });
});

async function ensureTestProductExists(page: any) {
  const productName = 'Тест_Ингредиент';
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

async function addIngredient(page: any, productName: string, quantity: number) {
  const ingRow = page.locator('.ing-row').first();
  await expect(ingRow).toBeVisible({ timeout: 5000 });
  const productSelect = ingRow.locator('select.p-sel');
  await productSelect.waitFor({ state: 'attached', timeout: 10000 });
  await page.waitForTimeout(300);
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

// Создание блюда

test('Создание рецепта: валидные данные с макросом', async ({ page }) => {
  await ensureTestProductExists(page);
  const recipeName = makeUniqueName("Тестовый_Рецепт_!второе");
  const timestamp = recipeName.split('_').pop()!;
  await page.click('#open-r-form');
  await page.fill('#r-name', recipeName);
  await page.fill('#r-portion', '250');
  const productSelect = page.locator('.ing-row select.p-sel').first();
  await productSelect.waitFor({ state: 'attached', timeout: 5000 });
  await page.waitForTimeout(200);
  await addIngredient(page, 'Тест_Ингредиент', 100);
  await page.click('#r-form button[type="submit"]');
  await expect(page.locator('#r-modal')).toBeHidden({ timeout: 15000 });
  await page.waitForTimeout(1000);
  await expect(page.locator('#r-list')).toContainText(timestamp);
  await expect(page.locator('#r-list')).toContainText('Второе');
});




test('Создание рецепта: валидные данные с явной категорией', async ({ page }) => {
  await ensureTestProductExists(page);
  const recipeName = makeUniqueName("Рецепт_Без_Макроса");
  const timestamp = recipeName.split('_').pop()!;
  await page.click('#open-r-form');
  await page.fill('#r-name', recipeName);
  await page.fill('#r-portion', '250');
  await page.selectOption('#r-cat-sel', 'Второе');
  await addIngredient(page, 'Тест_Ингредиент', 100);
  await page.click('#r-form button[type="submit"]');
  await expect(page.locator('#r-modal')).toBeHidden({ timeout: 15000 });
  await expect(page.locator('#r-list')).toContainText(timestamp);
  await expect(page.locator('#r-list')).toContainText('Второе');
});

//Эквивалентное разбиение на размер порции

test('Создание рецепта: порция = 100г (валидно)', async ({ page }) => {
  await ensureTestProductExists(page);
  const recipeName = makeUniqueName("Порция_Тест_!суп");
  const timestamp = recipeName.split('_').pop()!;
  await page.click('#open-r-form');
  await page.fill('#r-name', recipeName);
  
  await page.locator('#r-portion').evaluate((el, value) => {
    (el as HTMLInputElement).value = value;
    el.dispatchEvent(new Event('input', { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
    el.dispatchEvent(new Event('blur', { bubbles: true }));
  }, RECIPE_PORTION_VALID_1.toString());
  
  await addIngredient(page, 'Тест_Ингредиент', 50);
  await page.click('#r-form button[type="submit"]');
  await expect(page.locator('#r-modal')).toBeHidden({ timeout: 15000 });
  await expect(page.locator('#r-list')).toContainText(timestamp);
});

test('Создание рецепта: порция = 78г (валидно)', async ({ page }) => {
  await ensureTestProductExists(page);
  const recipeName = makeUniqueName("Порция_Тест_!суп");
  const timestamp = recipeName.split('_').pop()!;
  await page.click('#open-r-form');
  await page.fill('#r-name', recipeName);
  
  await page.locator('#r-portion').evaluate((el, value) => {
    (el as HTMLInputElement).value = value;
    el.dispatchEvent(new Event('input', { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
    el.dispatchEvent(new Event('blur', { bubbles: true }));
  }, RECIPE_PORTION_VALID_2.toString());
  
  await addIngredient(page, 'Тест_Ингредиент', 50);
  await page.click('#r-form button[type="submit"]');
  await expect(page.locator('#r-modal')).toBeHidden({ timeout: 15000 });
  await expect(page.locator('#r-list')).toContainText(timestamp);
});

test('Создание рецепта: порция = 0г (невалидно)', async ({ page }) => {
  await ensureTestProductExists(page);
  const recipeName = makeUniqueName("Порция_Тест_!суп");
  await page.click('#open-r-form');
  await page.fill('#r-name', recipeName);
  
  await page.locator('#r-portion').evaluate((el, value) => {
    (el as HTMLInputElement).value = value;
    el.dispatchEvent(new Event('input', { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
    el.dispatchEvent(new Event('blur', { bubbles: true }));
  }, RECIPE_PORTION_INVALID.toString());
  
  await addIngredient(page, 'Тест_Ингредиент', 50);
  await page.click('#r-form button[type="submit"]');
  await expect(page.locator('#r-modal')).toBeVisible();
});




// Создание блюд с разными максросами

test('Создание рецепта: макрос "!суп" определяет категорию', async ({ page }) => {
  await ensureTestProductExists(page);
  await page.click('#open-r-form');
  await page.fill('#r-name', RECIPE_MACRO_SOUP.name);
  await page.fill('#r-portion', '200');
  await addIngredient(page, 'Тест_Ингредиент', 100);
  await page.click('#r-form button[type="submit"]');
  await expect(page.locator('#r-modal')).toBeHidden();
  await expect(page.locator('#r-list')).toContainText(` ${RECIPE_MACRO_SOUP.expectedCategory}`);
});

test('Создание рецепта: макрос "!салат" определяет категорию', async ({ page }) => {
  await ensureTestProductExists(page);
  await page.click('#open-r-form');
  await page.fill('#r-name', RECIPE_MACRO_SALAD.name);
  await page.fill('#r-portion', '200');
  await addIngredient(page, 'Тест_Ингредиент', 100);
  await page.click('#r-form button[type="submit"]');
  await expect(page.locator('#r-modal')).toBeHidden();
  await expect(page.locator('#r-list')).toContainText(` ${RECIPE_MACRO_SALAD.expectedCategory}`);
});




// Чтение блюда

test('Чтение рецепта: просмотр деталей', async ({ page }) => {
  await ensureTestProductExists(page);
  const recipeName = makeUniqueName("CRUD_Read_!десерт");
  const timestamp = recipeName.split('_').pop()!;
  await page.click('#open-r-form');
  await page.fill('#r-name', recipeName);
  await page.fill('#r-portion', '300');
  await addIngredient(page, 'Тест_Ингредиент', 150);
  await page.click('#r-form button[type="submit"]');
  await expect(page.locator('#r-list')).toContainText(timestamp);
  
  const recipeCard = page.locator('#r-list').locator(`.card:has-text("${timestamp}")`);
  await recipeCard.locator('.btn-sm:first-child').click();
  await expect(page.locator('#r-detail')).toBeVisible();
  await page.click('#r-detail .close');
});




// Редактирование блюда

test('Редактирование рецепта: изменение размера порции', async ({ page }) => {
  await ensureTestProductExists(page);
  const recipeName = makeUniqueName("CRUD_Update_!десерт");
  const timestamp = recipeName.split('_').pop()!;
  await page.click('#open-r-form');
  await page.fill('#r-name', recipeName);
  await page.fill('#r-portion', '300');
  await addIngredient(page, 'Тест_Ингредиент', 150);
  await page.click('#r-form button[type="submit"]');
  await expect(page.locator('#r-list')).toContainText(timestamp);
  
  const recipeCard = page.locator('#r-list').locator(`.card:has-text("${timestamp}")`);
  await recipeCard.locator('.btn-sec').click();
  await page.fill('#r-portion', '400');
  await page.click('#r-form button[type="submit"]');
  await expect(page.locator('#r-list')).toContainText('400');
});




// Удаление блюда

test('Удаление рецепта', async ({ page }) => {
  await ensureTestProductExists(page);
  const recipeName = makeUniqueName("CRUD_Delete_!десерт");
  const timestamp = recipeName.split('_').pop()!;
  await page.click('#open-r-form');
  await page.fill('#r-name', recipeName);
  await page.fill('#r-portion', '300');
  await addIngredient(page, 'Тест_Ингредиент', 150);
  await page.click('#r-form button[type="submit"]');
  await expect(page.locator('#r-list')).toContainText(timestamp);
  
  page.on('dialog', dialog => dialog.accept());
  const recipeCard = page.locator('#r-list').locator(`.card:has-text("${timestamp}")`);
  await recipeCard.locator('.btn-danger').click();
  await expect(page.locator('#r-list')).not.toContainText(timestamp);
});