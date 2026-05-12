export const VALID_PRODUCT = {
  name: "Тестовый продукт",
  calories: 100,
  proteins: 10,
  fats: 5,
  carbs: 15,
  category: "Овощи",
  cooking_needed: "Готовый к употреблению",
  composition_text: "",
  photos: [] as string[],
  flags: [] as string[],
};

export const PRODUCT_NAME_MIN_VALID = "AB";
export const PRODUCT_NAME_TOO_SHORT = "A";

export const PRODUCT_CATEGORY_VEGETABLES = "Овощи";
export const PRODUCT_CATEGORY_MEAT = "Мясной";

export const PRODUCT_MACRO_VALID = {
  proteins: 33,
  fats: 33,
  carbs: 34
};

export const PRODUCT_MACRO_INVALID = {
  proteins: 34,
  fats: 34,
  carbs: 33
};

export const RECIPE_PORTION_VALID_1 = 100;
export const RECIPE_PORTION_VALID_2 = 78;
export const RECIPE_PORTION_INVALID = 0;

export const RECIPE_MACRO_SOUP = { name: "Суп !суп", expectedCategory: "Суп" };
export const RECIPE_MACRO_SALAD = { name: "Салат !салат", expectedCategory: "Салат" };


export function makeUniqueName(prefix: string): string {
  return `${prefix}_${Date.now()}`;
}

export function stripMacroFromName(name: string): string {
  const macros = ['!десерт', '!первое', '!второе', '!напиток', '!салат', '!суп', '!перекус'];
  let clean = name;
  for (const macro of macros) {
    clean = clean.replace(new RegExp(macro, 'gi'), '');
  }
  return clean
    .replace(/\s+/g, ' ')
    .replace(/_{2,}/g, '_')
    .replace(/^_|_$/g, '')
    .trim();
}