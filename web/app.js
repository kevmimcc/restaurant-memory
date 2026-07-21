const els = {
  search: document.getElementById('search'),
  status: document.getElementById('status'),
  lateAfter: document.getElementById('late-after'),
  wantsHours: document.getElementById('wants-hours'),
  list: document.getElementById('restaurant-list'),
  count: document.getElementById('result-count'),
  detail: document.getElementById('detail'),
  detailEmpty: document.getElementById('detail-empty'),
  addForm: document.getElementById('add-form'),
  addMessage: document.getElementById('add-message'),
  metaPill: document.getElementById('meta-pill'),
};

let state = {
  restaurants: [],
  selectedId: null,
};

async function init() {
  await loadMeta();
  bindEvents();
  await loadRestaurants();
}

function bindEvents() {
  [els.search, els.status, els.lateAfter, els.wantsHours].forEach((el) => {
    el.addEventListener('input', debounce(loadRestaurants, 150));
    el.addEventListener('change', loadRestaurants);
  });

  els.addForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    els.addMessage.textContent = 'Saving…';
    const formData = new FormData(els.addForm);
    const payload = Object.fromEntries(formData.entries());

    const res = await fetch('/api/restaurants', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    if (!res.ok) {
      els.addMessage.textContent = 'Could not save. Maybe duplicate name?';
      return;
    }

    const data = await res.json();
    els.addForm.reset();
    els.addMessage.textContent = `Added ${data.restaurant.canonical_name}`;
    await loadRestaurants();
    if (data.restaurant.id) {
      selectRestaurant(data.restaurant.id);
    }
  });
}

async function loadMeta() {
  const res = await fetch('/api/meta');
  const data = await res.json();
  els.metaPill.textContent = `Local app · port ${data.port}`;
}

async function loadRestaurants() {
  const params = new URLSearchParams();
  if (els.search.value.trim()) params.set('search', els.search.value.trim());
  if (els.status.value) params.set('status', els.status.value);
  if (els.lateAfter.value) params.set('late_after', els.lateAfter.value);
  if (els.wantsHours.checked) params.set('wants_hours', '1');

  const res = await fetch(`/api/restaurants?${params.toString()}`);
  const data = await res.json();
  state.restaurants = data.restaurants;
  renderList();

  if (state.selectedId && data.restaurants.some((r) => r.id === state.selectedId)) {
    await renderDetail(state.selectedId);
  } else if (data.restaurants.length) {
    await selectRestaurant(data.restaurants[0].id, false);
  } else {
    state.selectedId = null;
    els.detail.classList.add('hidden');
    els.detailEmpty.classList.remove('hidden');
    els.detailEmpty.textContent = 'No restaurants match those filters.';
  }
}

function renderList() {
  els.count.textContent = `${state.restaurants.length} result${state.restaurants.length === 1 ? '' : 's'}`;
  els.list.innerHTML = '';

  for (const restaurant of state.restaurants) {
    const card = document.createElement('article');
    card.className = 'card';
    if (restaurant.id === state.selectedId) card.classList.add('active');

    const dishes = restaurant.dishes?.length ? restaurant.dishes.slice(0, 2).join(', ') : 'No dishes saved yet';
    const cities = restaurant.cities?.length ? restaurant.cities.join(', ') : 'No city set';
    const closeTime = restaurant.latest_known_close_time || 'Unknown hours';
    const quickFlags = [
      restaurant.has_drive_through ? 'drive-through' : '',
      restaurant.good_for_late_night ? 'late night' : '',
      restaurant.good_for_quick_bite ? 'quick bite' : '',
      restaurant.good_for_groups ? 'groups' : '',
    ].filter(Boolean).join(' · ');

    card.innerHTML = `
      <h3>${escapeHtml(restaurant.canonical_name)}</h3>
      <div class="meta">${escapeHtml(restaurant.status)} · ${escapeHtml(restaurant.category || 'uncategorized')}</div>
      <div class="meta">${escapeHtml(cities)}</div>
      <div class="meta">Closes: ${escapeHtml(closeTime)}</div>
      <div class="meta">Saved: ${escapeHtml(dishes)}</div>
      ${quickFlags ? `<div class="meta">${escapeHtml(quickFlags)}</div>` : ''}
    `;
    card.addEventListener('click', () => selectRestaurant(restaurant.id));
    els.list.appendChild(card);
  }
}

async function selectRestaurant(id, scroll = true) {
  state.selectedId = id;
  renderList();
  await renderDetail(id);
  if (scroll) {
    els.detail.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }
}

async function renderDetail(id) {
  const res = await fetch(`/api/restaurants/${id}`);
  if (!res.ok) return;
  const data = await res.json();
  const r = data.restaurant;

  els.detailEmpty.classList.add('hidden');
  els.detail.classList.remove('hidden');

  const locationsHtml = data.locations.length
    ? `<ul>${data.locations.map((loc) => `<li><strong>${escapeHtml(loc.label || loc.city || 'Location')}</strong>${loc.city ? ` — ${escapeHtml(loc.city)}` : ''}${loc.latest_known_close_time ? ` · closes ${escapeHtml(loc.latest_known_close_time)}` : ''}${loc.notes ? `<br><small>${escapeHtml(loc.notes)}</small>` : ''}</li>`).join('')}</ul>`
    : '<div class="muted">No locations saved yet.</div>';

  const dishesHtml = data.saved_dishes.length
    ? `<ul>${data.saved_dishes.map((dish) => `<li><strong>${escapeHtml(dish.item_name)}</strong>${dish.dish_type ? ` — ${escapeHtml(dish.dish_type)}` : ''}${dish.notes ? `<br><small>${escapeHtml(dish.notes)}</small>` : ''}</li>`).join('')}</ul>`
    : '<div class="muted">No dishes saved yet.</div>';

  const aliasesHtml = data.aliases.length
    ? data.aliases.map((a) => `<span class="badge">${escapeHtml(a.alias_name)}</span>`).join('')
    : '<span class="muted">No aliases</span>';

  const tagsHtml = data.tags.length
    ? data.tags.map((tag) => `<span class="badge">${escapeHtml(tag)}</span>`).join('')
    : '<span class="muted">No tags</span>';

  const rawHtml = data.raw_mentions.length
    ? `<ul>${data.raw_mentions.map((m) => `<li>#${m.sequence_number}${m.group_name ? ` [${escapeHtml(m.group_name)}]` : ''} — ${escapeHtml(m.raw_text)}</li>`).join('')}</ul>`
    : '<div class="muted">No raw source lines linked.</div>';

  const visitsHtml = data.visits?.length
    ? `<ul>${data.visits.map((visit) => `<li><strong>${escapeHtml(visit.visited_on)}</strong>${visit.meal_period ? ` — ${escapeHtml(visit.meal_period)}` : ''}${visit.location_city ? ` · ${escapeHtml(visit.location_city)}` : ''}${visit.rating ? ` · rating ${escapeHtml(visit.rating)}/10` : ''}${visit.notes ? `<br><small>${escapeHtml(visit.notes)}</small>` : ''}</li>`).join('')}</ul>`
    : '<div class="muted">No visits logged yet.</div>';

  const decisionBadges = [
    r.has_drive_through ? 'drive-through' : '',
    r.supports_dine_in ? 'dine-in' : '',
    r.supports_takeout ? 'takeout' : '',
    r.supports_delivery ? 'delivery' : '',
    r.good_for_dinner ? 'good for dinner' : '',
    r.good_for_late_night ? 'good late night' : '',
    r.good_for_quick_bite ? 'good quick bite' : '',
    r.good_for_groups ? 'good for groups' : '',
  ].filter(Boolean).map((label) => `<span class="badge">${escapeHtml(label)}</span>`).join('') || '<span class="muted">No decision helpers yet</span>';

  els.detail.innerHTML = `
    <h2>${escapeHtml(r.canonical_name)}</h2>
    <div class="badges">
      <span class="badge">${escapeHtml(r.status)}</span>
      <span class="badge">${escapeHtml(r.category || 'uncategorized')}</span>
      <span class="badge">${r.wants_followup_hours ? 'needs hour research' : 'hours tracked'}</span>
    </div>
    <p>${escapeHtml(r.notes || 'No notes yet.')}</p>

    <div class="detail-section">
      <h3>Decision helpers</h3>
      <div class="badges">${decisionBadges}</div>
      ${r.area_summary ? `<p><strong>Area:</strong> ${escapeHtml(r.area_summary)}</p>` : ''}
      ${r.recommended_order ? `<p><strong>Recommended order:</strong> ${escapeHtml(r.recommended_order)}</p>` : ''}
      ${r.avoid_order_notes ? `<p><strong>Avoid / watch-outs:</strong> ${escapeHtml(r.avoid_order_notes)}</p>` : ''}
      ${r.assistant_tips ? `<p><strong>Assistant tips:</strong> ${escapeHtml(r.assistant_tips)}</p>` : ''}
    </div>

    <div class="detail-section">
      <h3>Aliases</h3>
      <div class="badges">${aliasesHtml}</div>
    </div>

    <div class="detail-section">
      <h3>Tags</h3>
      <div class="badges">${tagsHtml}</div>
    </div>

    <div class="detail-section">
      <h3>Locations</h3>
      ${locationsHtml}
    </div>

    <div class="detail-section">
      <h3>Saved dishes</h3>
      ${dishesHtml}
    </div>

    <div class="detail-section">
      <h3>Recent visits</h3>
      ${visitsHtml}
    </div>

    <div class="detail-section">
      <h3>Source notes</h3>
      ${rawHtml}
    </div>
  `;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}

function debounce(fn, delay) {
  let timeout;
  return (...args) => {
    clearTimeout(timeout);
    timeout = setTimeout(() => fn(...args), delay);
  };
}

init();
