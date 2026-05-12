const API = 'http://localhost:8000';
let products = [], recipes = [];
let pEditId = null, rEditId = null;

// ===== UTILS =====
const $ = id => document.getElementById(id);
const esc = t => String(t).replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
function getChecked(name) { 
    return [...new Set(
        [...document.querySelectorAll(`input[name="${name}"]:checked`)].map(c => c.value)
    )];
}function safeSetText(id, text) { const el = $(id); if(el) el.textContent = text; }
function safeSetHTML(id, html) { const el = $(id); if(el) el.innerHTML = html; }

function formatDateUTC7(dateString) {
    if (!dateString) return '—';
    const date = new Date(dateString);
    // Добавляем 7 часов напрямую
    date.setHours(date.getHours() + 7);
    return date.toLocaleString('ru-RU');
}

// ===== INIT =====
document.addEventListener('DOMContentLoaded', () => {
  populateSelects();
  initTabs();
  initModals();
  initForms();
  initFilters();
  initNutritionAutoCalc();
  loadData();
});

function populateSelects() {
  const pCats = ['Замороженный','Мясной','Овощи','Зелень','Специи','Крупы','Консервы','Жидкость','Сладости'];
  const pCook = ['Готовый к употреблению','Полуфабрикат','Требует приготовления'];
  const rCats = ['Десерт','Первое','Второе','Напиток','Салат','Суп','Перекус'];
  const flags = ['Веган','Без глютена','Без сахара'];
  const pSortOptions = [
      { label: 'Название', value: 'name' },
      { label: 'Калории', value: 'calories' },
      { label: 'Белки', value: 'proteins' },
      { label: 'Жиры', value: 'fats' },
      { label: 'Углеводы', value: 'carbs' }
  ];
  fillSelectWithLabels('p-sort', pSortOptions);
  fillSelectWithLabels('r-sort', [
      { label: 'Название', value: 'name' },
      { label: 'Калории', value: 'calories' },
      { label: 'Белки', value: 'proteins' },
      { label: 'Жиры', value: 'fats' },
      { label: 'Углеводы', value: 'carbs' },
      { label: 'Размер порции', value: 'portion_size' }
  ]);
  fillSelect('p-category', pCats); fillSelect('p-cat-sel', pCats);
  fillSelect('p-cooking', pCook); fillSelect('p-cook-sel', pCook);
  fillSelect('r-category', rCats); fillSelect('r-cat-sel', rCats);
  fillSelect('p-flags', flags); fillSelect('r-flags', flags);
}

function fillSelectWithLabels(id, options) {
    const el = $(id);
    if(!el) return;
    el.innerHTML = `<option value="">Сортировка</option>` + 
        options.map(o => `<option value="${o.value}">${o.label}</option>`).join('');
}

function fillSelect(id, opts) {
  const el = $(id);
  if(!el) return;
  const label = id.includes('sort') ? 'Сортировка' : id.includes('flag') ? 'Флаги' : id.includes('category') || id.includes('cooking') ? 'Все' : '';
  el.innerHTML = `<option value="">${label}</option>` + opts.map(o => `<option value="${o}">${o}</option>`).join('');
}

function initTabs() {
  document.querySelectorAll('.nav-btn').forEach(btn => btn.addEventListener('click', e => {
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
    e.target.classList.add('active');
    const tabId = e.target.dataset.tab === 'products' ? 'products-tab' : 'recipes-tab';
    $(tabId)?.classList.add('active');
  }));
}

function initModals() {
  const openMap = { 'open-p-form': 'p-modal', 'open-r-form': 'r-modal' };
  Object.entries(openMap).forEach(([btnId, modId]) => {
    $(btnId)?.addEventListener('click', () => {
      $(modId)?.showModal();
      if (modId === 'p-modal') resetPForm();
      if (modId === 'r-modal') resetRForm();
    });
  });
  document.querySelectorAll('.close').forEach(b => b.addEventListener('click', e => e.target.closest('.modal')?.close()));
  document.querySelectorAll('.modal').forEach(m => m.addEventListener('click', e => { if(e.target === m) m.close(); }));
}

function initFilters() {
  const loadP = () => loadProducts(getFilters('p'));
  const loadR = () => loadRecipes(getFilters('r'));

  // 🔥 Слушатели для фильтров (теперь с -filter)
  ['p-search', 'p-category', 'p-cooking', 'p-sort', 'p-order'].forEach(id => {
    const el = document.getElementById(id);
    if(el) el.addEventListener(el.id.includes('search') ? 'input' : 'change', loadP);
  });
  document.querySelectorAll('input[name="p-flag-filter"]').forEach(cb => cb.addEventListener('change', loadP));

  ['r-search', 'r-category', 'r-sort', 'r-order'].forEach(id => {
    const el = document.getElementById(id);
    if(el) el.addEventListener(el.id.includes('search') ? 'input' : 'change', loadR);
  });
  document.querySelectorAll('input[name="r-flag-filter"]').forEach(cb => cb.addEventListener('change', loadR));
}

function getFilters(prefix) {
    // 🔥 Теперь собираем по имени с суффиксом -filter
    const checkedFlags = [...document.querySelectorAll(`input[name="${prefix}-flag-filter"]:checked`)]
        .map(cb => cb.value);
    
    const flagsParam = checkedFlags.join(',');

    return {
        search: document.getElementById(`${prefix}-search`)?.value || '',
        category: document.getElementById(`${prefix}-category`)?.value || '',
        ...(prefix === 'p' ? { cooking_needed: document.getElementById('p-cooking')?.value || '' } : {}),
        flags: flagsParam,
        sort: document.getElementById(`${prefix}-sort`)?.value || '',
        order: document.getElementById(`${prefix}-order`)?.value || 'asc'
    };
}

// ===== API =====
async function loadProducts(f) {
  try {
    const p = new URLSearchParams(Object.entries(f).filter(([,v]) => v));
    const res = await fetch(`${API}/products/?${p}`);
    if(!res.ok) throw new Error((await res.json()).detail);
    products = await res.json();
    
    const html = products.map(p => `
      <div class="card">
        <div class="card-gallery">
          ${p.photos?.length ? p.photos.map((photo, i) => `
            <img src="${photo}" alt="${esc(p.name)}" class="gallery-img ${i === 0 ? 'active' : ''}" loading="lazy">
          `).join('') : '<div class="card-img empty">📷</div>'}
          ${p.photos?.length > 1 ? `
            <div class="gallery-nav">
              <button class="gallery-btn prev" onclick="moveGallery(this, -1)">‹</button>
              <span class="gallery-counter">${p.photos.length}</span>
              <button class="gallery-btn next" onclick="moveGallery(this, 1)">›</button>
            </div>
          ` : ''}
        </div>
        <div class="card-body">
          <h3>${esc(p.name)}</h3>
          <div class="card-meta"><span>🔥 ${p.calories} ккал</span><span>🥩 ${p.proteins}г</span><span>🧈 ${p.fats}г</span><span>🍞 ${p.carbs}г</span></div>
          <div class="card-meta"><span>📦 ${p.category}</span><span>🍳 ${p.cooking_needed}</span></div>
          ${p.flags?.length ? `<div class="flags">${p.flags.map(f=>`<span class="flag">${f}</span>`).join('')}</div>` : ''}
          <div class="card-meta"><time>📅 ${formatDateUTC7(p.created_at)}</time></div>
        </div>
        <div class="card-actions">
          <button class="btn btn-sm" onclick="viewProduct(${p.id})">👁️</button>
          <button class="btn btn-sm btn-sec" onclick="editProduct(${p.id})">✏️</button>
          <button class="btn btn-sm btn-danger" onclick="deleteProduct(${p.id})">🗑️</button>
        </div>
      </div>
    `).join('');

    renderList('p-list', html);
  } catch(e) { renderError('p-list', e.message); }
}

async function loadRecipes(f) {
  try {
    const p = new URLSearchParams(Object.entries(f).filter(([,v]) => v));
    const res = await fetch(`${API}/recipes/?${p}`);
    if(!res.ok) throw new Error((await res.json()).detail);
    recipes = await res.json();

    // 🔥 ВАЖНО: .join('') убирает запятые
    const html = recipes.map(r => `
      <div class="card">
        ${r.photos?.[0] ? `<div class="card-img"><img src="${r.photos[0]}" alt="${esc(r.name)}" loading="lazy"></div>` : '<div class="card-img empty">📷</div>'}
        <div class="card-body">
          <h3>${esc(r.name)}</h3>
          <div class="card-meta"><span>🔥 ${r.calories} ккал/порцию</span><span>🍽️ ${r.portion_size}г</span></div>
          <div class="card-meta"><span>🥗 ${r.category}</span><span>📦 ${r.products?.length || 0} ингред.</span></div>
          ${r.flags?.length ? `<div class="flags">${r.flags.map(f=>`<span class="flag">${f}</span>`).join('')}</div>` : ''}
          <div class="card-meta"><time>📅 ${new Date(r.created_at).toLocaleDateString()}</time></div>
        </div>
        <div class="card-actions">
          <button class="btn btn-sm" onclick="viewRecipe(${r.id})">👁️</button>
          <button class="btn btn-sm btn-sec" onclick="editRecipe(${r.id})">✏️</button>
          <button class="btn btn-sm btn-danger" onclick="deleteRecipe(${r.id})">🗑️</button>
        </div>
      </div>
    `).join(''); // <--- ВОТ ЭТО ИСПРАВЛЯЕТ ЗАПЯТЫЕ

    renderList('r-list', html);
  } catch(e) { renderError('r-list', e.message); }
}
function renderList(id, html) { const el = $(id); if(el) el.innerHTML = html || '<div class="loader">Ничего не найдено</div>'; }
function renderError(id, msg) { const el = $(id); if(el) el.innerHTML = `<div class="loader" style="color:var(--danger)">⚠️ ${esc(msg)}</div>`; }
// Навигация по галерее в карточке
window.moveGallery = (btn, direction) => {
  const gallery = btn.closest('.card-gallery');
  const images = gallery.querySelectorAll('.gallery-img');
  const activeImg = gallery.querySelector('.gallery-img.active');
  const currentIndex = Array.from(images).indexOf(activeImg);
  let newIndex = currentIndex + direction;
  
  if (newIndex < 0) newIndex = images.length - 1;
  if (newIndex >= images.length) newIndex = 0;
  
  activeImg?.classList.remove('active');
  images[newIndex]?.classList.add('active');
};

// Просмотр всех фото в модалке
window.viewProduct = async id => {
  try {
    const p = await (await fetch(`${API}/products/${id}`)).json();
    safeSetText('d-p-name', p.name);
    
    // 🔥 Показываем ВСЕ фотографии
    const galleryHtml = p.photos?.length ? `
      <div class="detail-gallery">
        ${p.photos.map((photo, i) => `
          <img src="${photo}" alt="${esc(p.name)} ${i+1}" class="detail-gallery-img">
        `).join('')}
      </div>
    ` : '<div class="card-img empty">📷 Нет фото</div>';
    
    safeSetHTML('d-p-photo', galleryHtml);
    
    safeSetText('d-p-cat', p.category);
    safeSetText('d-p-cook', p.cooking_needed);
    safeSetText('d-p-nutr', `🔥 ${p.calories} ккал | 🥩 ${p.proteins}г | 🧈 ${p.fats}г | 🍞 ${p.carbs}г`);
    safeSetHTML('d-p-flags', p.flags?.length ? p.flags.map(f=>`<span class="flag">${f}</span>`).join(' ') : '—');
    safeSetText('d-p-comp', p.composition_text || 'Не указан');
    safeSetText('d-p-created', formatDateUTC7(p.created_at));
    safeSetText('d-p-updated', p.updated_at ? formatDateUTC7(p.updated_at) : 'Не изменялось');
    $('p-detail')?.showModal();
  } catch(e) { alert('Ошибка: ' + e.message); }
};
// ===== FORMS =====
function initForms() {
  const pForm = $('p-form');
  if(pForm) {
    pForm.addEventListener('submit', async e => {
      e.preventDefault();
      const data = {
        name: $('p-name').value, calories: +$('p-cal').value, proteins: +$('p-prot').value,
        fats: +$('p-fat').value, carbs: +$('p-carb').value, category: $('p-cat-sel').value,
        cooking_needed: $('p-cook-sel').value, composition_text: $('p-comp')?.value || null,
        photos: $('p-photos')?.value.split(',').map(s=>s.trim()).filter(Boolean) || [],
        flags: getChecked('flag')
      };
      if(data.proteins + data.fats + data.carbs > 100) return alert('Сумма БЖУ ≤ 100 г');
      await saveData('products', data, pEditId, 'p-modal');
    });
  }

  const addIngBtn = $('add-ing');
  if(addIngBtn) addIngBtn.addEventListener('click', addIngRow);
  
  const rForm = $('r-form');
  if(rForm) {
    rForm.addEventListener('submit', async e => {
      e.preventDefault();
      const rows = [...document.querySelectorAll('.ing-row')];
      const products = rows.map(r => ({ product_id: +r.querySelector('select').value, quantity: +r.querySelector('input').value })).filter(x => x.product_id && x.quantity > 0);
      if(!products.length) return alert('Добавьте хотя бы один продукт');
      
      const data = {
        name: $('r-name').value, portion_size: +$('r-portion').value, category: $('r-cat-sel').value || null,
        photos: $('r-photos')?.value.split(',').map(s=>s.trim()).filter(Boolean) || [], flags: getChecked('r-flag'), products,
        calories: $('r-cal')?.value ? +$('r-cal').value : undefined,
        proteins: $('r-prot')?.value ? +$('r-prot').value : undefined,
        fats: $('r-fat')?.value ? +$('r-fat').value : undefined,
        carbs: $('r-carb')?.value ? +$('r-carb').value : undefined
      };
      await saveData('recipes', data, rEditId, 'r-modal');
    });
  }
}

function addIngRow(pid='', qty='') {
  const list = $('r-ing-list');
  if(!list) return;
  const div = document.createElement('div'); div.className = 'ing-row';
  div.innerHTML = `<select class="p-sel"><option value="">Продукт</option>${products.map(p=>`<option value="${p.id}" ${p.id==pid?'selected':''}>${esc(p.name)}</option>`).join('')}</select>
                   <input type="number" placeholder="г" step="0.01" min="0.1" value="${qty}" required>
                   <button type="button" class="btn btn-sm btn-danger" onclick="this.closest('.ing-row').remove()">✕</button>`;
  list.appendChild(div);
}

function resetPForm() { 
  pEditId = null; 
  const form = $('p-form');
  if(form) form.reset(); 
  safeSetText('p-modal-title', 'Новый продукт');
}

function resetRForm() { 
  rEditId = null; 
  const form = $('r-form');
  if(form) form.reset();

  ['r-cal', 'r-prot', 'r-fat', 'r-carb'].forEach(id => {
      const el = $(id);
      if (el) {
          el.value = '';
          delete el.dataset.userEdited;
      }
  });

  const list = $('r-ing-list');
  if(list) list.innerHTML = '';
  addIngRow();
  safeSetText('r-modal-title', 'Новое блюдо');
}

// ===== AUTO-CALCULATE NUTRITION =====
function calculateRecipeNutrition() {
    const rows = [...document.querySelectorAll('.ing-row')];
    let totalCal = 0, totalProt = 0, totalFat = 0, totalCarb = 0;
    
    for (const row of rows) {
        const select = row.querySelector('select');
        const input = row.querySelector('input');
        const productId = +select.value;
        const quantity = +input.value || 0;
        
        if (!productId || quantity <= 0) continue;
        
        const product = products.find(p => p.id === productId);
        if (product) {
            // Пересчёт на указанное количество (продукты хранятся на 100г)
            const factor = quantity / 100;
            totalCal += product.calories * factor;
            totalProt += product.proteins * factor;
            totalFat += product.fats * factor;
            totalCarb += product.carbs * factor;
        }
    }
    
    // Округляем до 2 знаков
    return {
        cal: Math.round(totalCal * 100) / 100,
        prot: Math.round(totalProt * 100) / 100,
        fat: Math.round(totalFat * 100) / 100,
        carb: Math.round(totalCarb * 100) / 100
    };
}

// Обновляем поля, только если пользователь не редактировал их вручную
function updateNutritionFields(values) {
    ['r-cal', 'r-prot', 'r-fat', 'r-carb'].forEach(id => {
        const el = $(id);
        if (el && !el.dataset.userEdited) {
            el.value = values[id.replace('r-', '')];
        }
    });
}

// Отслеживаем ручное редактирование полей
function initNutritionAutoCalc() {
    // Помечаем поле как "редактируемое пользователем" при фокусе
    ['r-cal', 'r-prot', 'r-fat', 'r-carb'].forEach(id => {
        const el = $(id);
        if (el) {
            el.addEventListener('focus', () => { el.dataset.userEdited = 'true'; });
            // Если пользователь очистил поле — разрешаем авто-заполнение снова
            el.addEventListener('input', () => { 
                if (el.value === '') delete el.dataset.userEdited; 
            });
        }
    });
    
    // Пересчёт при изменении состава
    const ingList = $('r-ing-list');
    if (ingList) {
        ingList.addEventListener('change', (e) => {
            if (e.target.closest('.ing-row')) {
                const values = calculateRecipeNutrition();
                updateNutritionFields(values);
            }
        });
    }
    
    // Пересчёт при добавлении/удалении строки
    const addBtn = $('add-ing');
    if (addBtn) {
        addBtn.addEventListener('click', () => {
            setTimeout(() => {
                const values = calculateRecipeNutrition();
                updateNutritionFields(values);
            }, 50);
        });
    }
    
    // Пересчёт при удалении строки (делегирование)
    document.addEventListener('click', (e) => {
        if (e.target.closest('.ing-row')?.querySelector('button')) {
            setTimeout(() => {
                const values = calculateRecipeNutrition();
                updateNutritionFields(values);
            }, 50);
        }
    });
}

async function saveData(endpoint, data, id, modalId) {
  try {
    const res = await fetch(id ? `${API}/${endpoint}/${id}` : `${API}/${endpoint}/`, { 
      method: id ? 'PUT' : 'POST', 
      headers: { 'Content-Type': 'application/json' }, 
      body: JSON.stringify(data) 
    });
    
    if (!res.ok) { 
        const error = await res.json();
        
        let errorMsg = 'Неизвестная ошибка';
        
        if (error?.detail && Array.isArray(error.detail) && error.detail.length > 0) {
          const firstError = error.detail[0];
          errorMsg = (firstError.msg || firstError.message || JSON.stringify(firstError))
            .replace(/^Value error,\s*/i, '');
        } else if (typeof error?.detail === 'string') {
          errorMsg = error.detail;
        }
        
        alert('Ошибка сохранения:\n\n' + errorMsg);
        return;
      }
    
    const activeTab = document.querySelector('.nav-btn.active')?.dataset.tab;
    console.log(`💾 Saved ${endpoint}, was on tab: ${activeTab}`);
    
    $(modalId)?.close(); 
    loadData(); 
    
    if (modalId === 'r-modal') {
        document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
        
        const recipesBtn = document.querySelector('[data-tab="recipes"]');
        const recipesTab = document.getElementById('recipes-tab');
        
        recipesBtn?.classList.add('active');
        recipesTab?.classList.add('active');
        console.log('🔄 Forced recipes tab active');
    }
    
    if (modalId === 'p-modal') resetPForm(); 
    else resetRForm();
    
  } catch(e) { 
    alert('Ошибка: ' + e.message); 
  }
}

window.viewProduct = async id => {
  try {
    const p = await (await fetch(`${API}/products/${id}`)).json();
    safeSetText('d-p-name', p.name);
    safeSetHTML('d-p-photo', p.photos?.[0] ? `<img src="${p.photos[0]}" alt="${esc(p.name)}">` : '<div class="card-img empty">📷 Нет фото</div>');
    safeSetText('d-p-cat', p.category);
    safeSetText('d-p-cook', p.cooking_needed);
    safeSetText('d-p-nutr', `🔥 ${p.calories} ккал | 🥩 ${p.proteins}г | 🧈 ${p.fats}г | 🍞 ${p.carbs}г`);
    safeSetHTML('d-p-flags', p.flags?.length ? p.flags.map(f=>`<span class="flag">${f}</span>`).join(' ') : '—');
    safeSetText('d-p-comp', p.composition_text || 'Не указан');
    safeSetText('d-p-created', formatDateUTC7(p.created_at));
    safeSetText('d-p-updated', p.updated_at ? formatDateUTC7(p.updated_at) : 'Не изменялось');
    $('p-detail')?.showModal();
  } catch(e) { alert('Ошибка: ' + e.message); }
};

window.editProduct = async id => {
  try {
    const p = await (await fetch(`${API}/products/${id}`)).json();
    pEditId = id;
    const form = $('p-form');
    if(form) form.reset();
    
    const fields = {
      'p-name': p.name, 'p-cal': p.calories, 'p-prot': p.proteins,
      'p-fat': p.fats, 'p-carb': p.carbs, 'p-cat-sel': p.category,
      'p-cook-sel': p.cooking_needed, 'p-comp': p.composition_text || '',
      'p-photos': p.photos?.join(', ') || ''
    };
    Object.entries(fields).forEach(([id, val]) => {
      const el = $(id);
      if(el) el.value = val;
    });
    
    document.querySelectorAll('input[name="flag"]').forEach(cb => cb.checked = p.flags?.includes(cb.value));
    safeSetText('p-modal-title', 'Редактировать продукт');
    $('p-modal')?.showModal();
  } catch(e) { alert('Ошибка: ' + e.message); }
};

window.deleteProduct = async id => {
  if(!confirm('Удалить продукт?')) return;
  try { 
    const res = await fetch(`${API}/products/${id}`, {method:'DELETE'}); 
    if(!res.ok) throw new Error((await res.json()).detail); 
    loadData(); 
  } catch(e) { alert(e.message); }
};

window.viewRecipe = async id => {
  try {
    const r = await (await fetch(`${API}/recipes/${id}`)).json();
    const prodNames = {};
    for(const p of r.products) {
      try {
        const prod = await (await fetch(`${API}/products/${p.product_id}`)).json();
        prodNames[p.product_id] = prod.name;
      } catch(e) { prodNames[p.product_id] = 'ID:'+p.product_id; }
    }
    
    safeSetText('d-r-name', r.name);
    safeSetHTML('d-r-photo', r.photos?.[0] ? `<img src="${r.photos[0]}" alt="${esc(r.name)}">` : '<div class="card-img empty">📷 Нет фото</div>');
    safeSetText('d-r-cat', r.category);
    safeSetText('d-r-portion', `${r.portion_size} г`);
    safeSetText('d-r-nutr', `🔥 ${r.calories} ккал | 🥩 ${r.proteins}г | 🧈 ${r.fats}г | 🍞 ${r.carbs}г`);
    safeSetHTML('d-r-flags', r.flags?.length ? r.flags.map(f=>`<span class="flag">${f}</span>`).join(' ') : '—');
    safeSetHTML('d-r-ings', r.products.map(p => `<li><span>${prodNames[p.product_id] || 'ID:'+p.product_id}</span><b>${p.quantity} г</b></li>`).join(''));
    safeSetText('d-r-created', formatDateUTC7(r.created_at));
    safeSetText('d-r-updated', r.updated_at ? formatDateUTC7(r.updated_at) : 'Не изменялось');
    $('r-detail')?.showModal();
  } catch(e) { alert('Ошибка: ' + e.message); }
};

window.editRecipe = async id => {
  try {
    const r = await (await fetch(`${API}/recipes/${id}`)).json();
    rEditId = id;
    const form = $('r-form');
    if(form) form.reset();
    const list = $('r-ing-list');
    if(list) list.innerHTML = '';
    
    const fields = {
      'r-name': r.name, 'r-portion': r.portion_size,
      'r-cal': r.calories||'', 'r-prot': r.proteins||'', 'r-fat': r.fats||'', 'r-carb': r.carbs||'',
      'r-cat-sel': r.category || '', 'r-photos': r.photos?.join(', ') || ''
    };
    Object.entries(fields).forEach(([id, val]) => {
      const el = $(id);
      if(el) el.value = val;
    });
    
    document.querySelectorAll('input[name="r-flag"]').forEach(cb => cb.checked = r.flags?.includes(cb.value));
    r.products?.forEach(p => addIngRow(p.product_id, p.quantity));
    safeSetText('r-modal-title', 'Редактировать блюдо');
    $('r-modal')?.showModal();
  } catch(e) { alert('Ошибка: ' + e.message); }
};

window.deleteRecipe = async id => {
  if(!confirm('Удалить блюдо?')) return;
  try { 
    await fetch(`${API}/recipes/${id}`, {method:'DELETE'}); 
    loadData(); 
  } catch(e) { alert(e.message); }
};

function loadData() { loadProducts(getFilters('p')); loadRecipes(getFilters('r')); }

// ===== GLOBAL EXPORT =====
window.viewProduct = window.viewProduct;
window.editProduct = window.editProduct;
window.deleteProduct = window.deleteProduct;
window.viewRecipe = window.viewRecipe;
window.editRecipe = window.editRecipe;
window.deleteRecipe = window.deleteRecipe;