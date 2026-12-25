const API = '/api';

// Server data. Times from the API are in HOURS; processing times are shown
// and entered in MINUTES in the UI and converted before sending.
const data = { orders: [], machines: [], times: [] };
const $ = id => document.getElementById(id);

const round = (n, digits = 2) => Number(Number(n).toFixed(digits));
const euro = n => Number(n).toFixed(2) + ' €';
const hours = n => round(n, 2) + ' h';
const minutesToHours = m => Number(m) / 60;          // UI -> API
const hoursToMinutes = h => round(Number(h) * 60, 4); // API -> UI

function safe(text) {
  return String(text).replace(/[&<>"']/g, c => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
  ));
}

let messageTimer;
function showMessage(text, isError) {
  $('message').textContent = text;
  $('message').className = isError ? 'error' : '';
  clearTimeout(messageTimer);
  messageTimer = setTimeout(() => { $('message').textContent = ''; }, 4000);
}

async function request(method, url, body) {
  const response = await fetch(API + url, {
    method: method,
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined
  }).catch(() => { throw new Error('Could not connect to the server.'); });

  // Session expired or not logged in: go to the login page.
  if (response.status === 401) {
    window.location.href = '/login.html';
    throw new Error('Please sign in.');
  }

  const result = await response.json().catch(() => null);
  if (!response.ok) throw new Error((result && result.message) || 'Server error (' + response.status + ').');
  return result;
}

/* ===== Data lookup ===== */

const timeOf = (orderId, machineId) =>
  data.times.find(t => t.orderId === orderId && t.machineId === machineId);

async function loadAll() {
  try {
    const [orders, machines, times] = await Promise.all([
      request('GET', '/orders'),
      request('GET', '/machines'),
      request('GET', '/processing-times')
    ]);
    data.orders = orders;
    data.machines = machines;
    data.times = times;
  } catch (error) {
    showMessage(error.message, true);
  }
  renderAll();
}

function renderAll() {
  showOrders();
  showMachines();
  showOrderTimeFields();
  showTimes();
  showOrderPicker();
  $('count-orders').textContent = data.orders.length;
  $('count-machines').textContent = data.machines.length;
}

/* ===== Orders ===== */

function showOrders() {
  let html = '';
  for (const o of data.orders) {
    const perMachine = data.machines.map(m => {
      const t = timeOf(o.id, m.id);
      return `${safe(m.name)}: ${t ? hoursToMinutes(t.time) : '–'}`;
    }).join(' · ') || '–';
    html += `<tr><td>${safe(o.name)}</td><td>${euro(o.profitPerUnit)}</td><td>${perMachine}</td>
      <td class="actions"><button class="edit" title="Edit" data-list="orders" data-id="${o.id}"><i class="bi bi-pencil"></i></button></td></tr>`;
  }
  $('orders-rows').innerHTML = html || '<tr><td colspan="4" class="empty">Nothing here yet.</td></tr>';
}

// Per-machine minute inputs inside the order form (kept while the list refreshes).
function showOrderTimeFields() {
  const box = $('orderTimesFields');
  const kept = {};
  for (const input of box.querySelectorAll('input')) kept[input.dataset.machine] = input.value;

  if (!data.machines.length) {
    box.innerHTML = '<p class="note">Add machines first to set production times.</p>';
    return;
  }
  box.innerHTML = data.machines.map(m => `
    <label>${safe(m.name)}
      <input class="form-control" type="number" min="0" step="any" required placeholder="min"
             data-machine="${m.id}" value="${safe(kept[m.id] ?? '')}">
      <small class="invalid-feedback">Enter minutes, 0 or more.</small>
    </label>`).join('');
}

$('orderForm').onsubmit = async function (event) {
  event.preventDefault();
  const form = event.target;
  form.classList.add('was-validated');
  if (!form.checkValidity()) return showMessage('Please fill in the highlighted fields correctly.', true);

  const name = form.elements.name.value.trim();
  if (name.length < 2) return showMessage('Name must have at least 2 characters.', true);

  const id = form.elements.id.value;
  const body = { name: name, profitPerUnit: Number(form.elements.profitPerUnit.value) };
  const times = [...form.querySelectorAll('input[data-machine]')]
    .filter(input => input.value !== '')
    .map(input => ({ machineId: Number(input.dataset.machine), minutes: Number(input.value) }));

  let order;
  try {
    order = id ? await request('PUT', '/orders/' + id, body) : await request('POST', '/orders', body);
  } catch (error) {
    return showMessage(error.message, true);
  }

  // The order exists now; processing times are saved one by one (minutes -> hours).
  let failure = '';
  for (const t of times) {
    try {
      await request('PUT', '/processing-times', {
        orderId: order.id, machineId: t.machineId, time: minutesToHours(t.minutes)
      });
    } catch (error) {
      failure = error.message;
      break;
    }
  }

  resetForm(form);
  await loadAll();
  if (failure) showMessage('Order saved, but processing times were not: ' + failure, true);
  else showMessage(id ? 'Changes saved.' : 'Added successfully.');
};

function editOrder(id) {
  const order = data.orders.find(o => o.id === id);
  if (!order) return;
  const form = $('orderForm');
  form.elements.id.value = order.id;
  form.elements.name.value = order.name;
  form.elements.profitPerUnit.value = order.profitPerUnit;
  for (const input of form.querySelectorAll('input[data-machine]')) {
    const t = timeOf(order.id, Number(input.dataset.machine));
    input.value = t ? hoursToMinutes(t.time) : '';
  }
  enterEditMode(form);
}

/* ===== Machines (API values are in hours) ===== */

function showMachines() {
  let html = '';
  for (const m of data.machines) {
    const notSet = !(m.continuousPrintingTime > 0);
    html += `<tr>
      <td>${safe(m.name)}</td>
      <td>${hours(m.availableTimePerDay)}</td>
      <td>${notSet ? '<span class="error">not set</span>' : hours(m.continuousPrintingTime)}</td>
      <td>${hours(m.maintenanceTime)}</td>
      <td class="actions"><button class="edit" title="Edit" data-list="machines" data-id="${m.id}"><i class="bi bi-pencil"></i></button></td>
    </tr>`;
  }
  $('machines-rows').innerHTML = html || '<tr><td colspan="5" class="empty">Nothing here yet.</td></tr>';
}

$('machineForm').onsubmit = async function (event) {
  event.preventDefault();
  const form = event.target;
  form.classList.add('was-validated');
  if (!form.checkValidity()) return showMessage('Please fill in the highlighted fields correctly.', true);

  const name = form.elements.name.value.trim();
  if (name.length < 2) return showMessage('Name must have at least 2 characters.', true);

  const id = form.elements.id.value;
  const body = {
    name: name,
    availableTimePerDay: Number(form.elements.availableTimePerDay.value),
    continuousPrintingTime: Number(form.elements.continuousPrintingTime.value),
    maintenanceTime: Number(form.elements.maintenanceTime.value)
  };
  try {
    if (id) await request('PUT', '/machines/' + id, body);
    else await request('POST', '/machines', body);
    resetForm(form);
    await loadAll();
    showMessage(id ? 'Changes saved.' : 'Added successfully.');
  } catch (error) {
    showMessage(error.message, true);
  }
};

function editMachine(id) {
  const machine = data.machines.find(m => m.id === id);
  if (!machine) return;
  const form = $('machineForm');
  form.elements.id.value = machine.id;
  form.elements.name.value = machine.name;
  form.elements.availableTimePerDay.value = round(machine.availableTimePerDay, 6);
  // A stored zero means "not configured": leave the field empty so it must be filled in.
  form.elements.continuousPrintingTime.value =
    machine.continuousPrintingTime > 0 ? round(machine.continuousPrintingTime, 6) : '';
  form.elements.maintenanceTime.value = round(machine.maintenanceTime, 6);
  enterEditMode(form);
}

/* ===== Shared form helpers ===== */

function enterEditMode(form) {
  form.querySelector('span[data-label]').textContent = 'Save Changes';
  form.querySelector('.cancel').hidden = false;
  form.classList.remove('was-validated');
  form.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function resetForm(form) {
  form.reset();
  for (const input of form.querySelectorAll('input[data-machine]')) input.value = '';
  form.classList.remove('was-validated');
  if (form.elements.id) form.elements.id.value = '';
  const label = form.querySelector('span[data-label]');
  if (label) label.textContent = label.dataset.label;
  const cancel = form.querySelector('.cancel');
  if (cancel) cancel.hidden = true;
}

for (const form of document.querySelectorAll('form[data-list]')) {
  form.querySelector('.cancel').onclick = () => resetForm(form);
}

document.addEventListener('click', event => {
  const button = event.target.closest('button.edit');
  if (!button) return;
  const id = Number(button.dataset.id);
  if (button.dataset.list === 'orders') editOrder(id);
  else editMachine(id);
});

/* ===== Processing times (orders x machines, entered in minutes) ===== */

function showTimes() {
  if (!data.orders.length || !data.machines.length) {
    $('timesTable').innerHTML = '<tbody><tr><td class="empty">Add orders and machines first.</td></tr></tbody>';
    return;
  }
  let html = '<thead><tr><th>Order</th>' +
    data.machines.map(m => `<th>${safe(m.name)} (min)</th>`).join('') + '</tr></thead><tbody>';
  for (const order of data.orders) {
    html += `<tr><td>${safe(order.name)}</td>`;
    for (const machine of data.machines) {
      const found = timeOf(order.id, machine.id);
      const value = found ? hoursToMinutes(found.time) : '';
      html += `<td><input class="form-control" type="number" min="0" step="any" value="${value}"
                data-original="${value}" data-order="${order.id}" data-machine="${machine.id}"></td>`;
    }
    html += '</tr>';
  }
  $('timesTable').innerHTML = html + '</tbody>';
}

$('timesForm').onsubmit = async function (event) {
  event.preventDefault();
  const form = event.target;
  form.classList.add('was-validated');
  if (!form.checkValidity()) return showMessage('Processing times must be numbers 0 or more.', true);

  // Only send cells that were filled in and changed.
  const changed = [...$('timesTable').querySelectorAll('input')]
    .filter(i => i.value !== '' && i.value !== i.dataset.original);
  if (!changed.length) return showMessage('Nothing to save.');

  try {
    for (const input of changed) {
      await request('PUT', '/processing-times', {
        orderId: Number(input.dataset.order),
        machineId: Number(input.dataset.machine),
        time: minutesToHours(input.value)
      });
    }
    form.classList.remove('was-validated');
    await loadAll();
    showMessage('Processing times saved.');
  } catch (error) {
    await loadAll();
    showMessage(error.message, true);
  }
};

/* ===== Optimization ===== */

const pad = n => String(n).padStart(2, '0');
const isoDate = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

function periodDays() {
  const start = $('startDate').value;
  const end = $('endDate').value;
  if (!start || !end) return null;
  const days = Math.round((Date.parse(end) - Date.parse(start)) / 86400000) + 1;
  return days >= 1 ? days : null;
}

function updatePeriodInfo() {
  const days = periodDays();
  if (pickers.endDate) pickers.endDate.set('minDate', $('startDate').value || null);
  else $('endDate').min = $('startDate').value;
  $('periodInfo').textContent = days ? `Period: ${days} day${days === 1 ? '' : 's'} (both dates included)` : '';
}

function selectedOrderIds() {
  return [...$('orderPicker').querySelectorAll('input:checked')].map(i => Number(i.value));
}

function updateSelectAll() {
  const boxes = [...$('orderPicker').querySelectorAll('input')];
  $('selectAll').checked = boxes.length > 0 && boxes.every(b => b.checked);
}

// Keeps the user's selection across reloads; orders seen for the first time start selected.
const knownOrders = new Set();
function showOrderPicker() {
  const picked = new Set(selectedOrderIds());
  $('orderPicker').innerHTML = data.orders.map(o => {
    const checked = picked.has(o.id) || !knownOrders.has(o.id);
    knownOrders.add(o.id);
    return `<label class="check"><input type="checkbox" value="${o.id}" ${checked ? 'checked' : ''}> ${safe(o.name)}</label>`;
  }).join('') || '<p class="note">Add orders first.</p>';
  updateSelectAll();
}

$('orderPicker').addEventListener('change', updateSelectAll);
$('selectAll').onchange = () => {
  for (const box of $('orderPicker').querySelectorAll('input')) box.checked = $('selectAll').checked;
};
$('startDate').onchange = () => {
  if ($('endDate').value && $('endDate').value < $('startDate').value) setDate('endDate', $('startDate').value);
  updatePeriodInfo();
};
$('endDate').onchange = updatePeriodInfo;

// Dates are shown as DD.MM.YYYY (week starts on Monday) but stay YYYY-MM-DD in the input value
// and in the API request. Falls back to the native date input if flatpickr cannot be loaded.
const pickers = {};
function setupDatePicker(id) {
  if (!window.flatpickr) return;
  pickers[id] = flatpickr($(id), {
    locale: { firstDayOfWeek: 1 },
    dateFormat: 'Y-m-d',
    altInput: true,
    altFormat: 'd.m.Y',
    altInputClass: 'form-control',
    allowInput: false,
    disableMobile: true,
    onChange: () => $(id).dispatchEvent(new Event('change'))
  });
}
function setDate(id, value) {
  if (pickers[id]) pickers[id].setDate(value, false); else $(id).value = value;
}

// Same rules as the backend, so the user gets a clear message before the request.
function findMissingData(orderIds) {
  if (!data.machines.length) return 'Add at least one machine first.';
  const unset = data.machines.find(m => !(m.continuousPrintingTime > 0));
  if (unset) return `Machine "${unset.name}" needs a continuous printing time.`;

  for (const order of data.orders.filter(o => orderIds.includes(o.id))) {
    let positive = false;
    for (const machine of data.machines) {
      const t = timeOf(order.id, machine.id);
      if (!t) return `Missing processing time: ${order.name} on ${machine.name}.`;
      if (t.time > 0) positive = true;
    }
    if (!positive) return `Order "${order.name}" needs a positive processing time on at least one machine.`;
  }
  return '';
}

function showPlanError(text) {
  $('result').hidden = true;
  $('count-profit').textContent = euro(0);
  $('planInfo').textContent = text;
  showMessage(text, true);
}

$('optimizeForm').onsubmit = async function (event) {
  event.preventDefault();
  $('planInfo').textContent = '';

  const startDate = $('startDate').value;
  const endDate = $('endDate').value;
  if (!startDate || !endDate) return showPlanError('Choose the start and end dates.');
  if (startDate > endDate) return showPlanError('Start date cannot be after end date.');

  const orderIds = selectedOrderIds();
  if (!orderIds.length) return showPlanError('Select at least one order.');

  const missing = findMissingData(orderIds);
  if (missing) return showPlanError(missing);

  const button = $('optimizeButton');
  const buttonHtml = button.innerHTML;
  button.disabled = true;
  button.textContent = 'Calculating...';

  try {
    const plan = await request('POST', '/optimize', { startDate, endDate, orderIds });
    if (plan.status !== 'optimal') return showPlanError(plan.message || 'Optimization failed. Please try again.');
    showPlan(plan);
  } catch (error) {
    showPlanError(error.message);
  } finally {
    button.disabled = false;
    button.innerHTML = buttonHtml;
  }
};

// Response (see API_CONTRACT.md): machine times are in hours.
function showPlan(plan) {
  $('result').hidden = false;
  $('totalProfit').textContent = euro(plan.totalProfit);
  $('count-profit').textContent = euro(plan.totalProfit);
  $('planPeriod').textContent = `${plan.startDate} – ${plan.endDate}`;

  const maxProfit = Math.max(...plan.items.map(i => i.profit), 1);
  let html = '';
  let total = 0;
  for (const item of plan.items) {
    html += `<tr>
      <td>${safe(item.orderName)}</td>
      <td>${item.quantity}</td>
      <td>${euro(item.profit)}</td>
      <td><progress value="${item.profit}" max="${maxProfit}"></progress></td>
    </tr>`;
    total += item.quantity;
  }
  $('planRows').innerHTML = html + `<tr class="total"><td>Total</td><td>${total}</td><td>${euro(plan.totalProfit)}</td><td></td></tr>`;

  $('loadList').innerHTML = plan.machines.map(m => `
    <li><span>${safe(m.machineName)}</span><span>${round(m.utilizationPercent, 1)}%</span>
    <progress value="${m.used}" max="${m.available || 1}"></progress>
    <small>Printing: ${hours(m.printingTime)} · Maintenance: ${m.maintenanceCount}× (${hours(m.maintenanceTime)}) ·
    Remaining: ${hours(m.remaining)} of ${hours(m.available)}</small></li>`).join('');
}

/* ===== User and role ===== */

// The server checks every request; the UI only hides what a viewer cannot do.
async function loadUser() {
  try {
    const user = await request('GET', '/me');
    $('userName').textContent = user.username;
    $('userRole').textContent = user.role;
    document.body.classList.toggle('read-only', user.role !== 'planner');
  } catch (error) {
    showMessage(error.message, true);
  }
}

$('logoutButton').onclick = async function () {
  try {
    await request('POST', '/logout');
  } catch (error) {
    // Logged out already or server unreachable: go to the login page anyway.
  }
  window.location.href = '/login.html';
};

/* ===== Start ===== */

(function init() {
  loadUser();
  const today = new Date();
  const weekLater = new Date(today.getFullYear(), today.getMonth(), today.getDate() + 6);
  setupDatePicker('startDate');
  setupDatePicker('endDate');
  setDate('startDate', isoDate(today));
  setDate('endDate', isoDate(weekLater));
  updatePeriodInfo();
  loadAll();
})();