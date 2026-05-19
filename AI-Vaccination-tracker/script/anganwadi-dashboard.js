// Scoped dashboard module to avoid polluting globals and duplicate declarations
(function () {
  const API_BASE = (window.__API_BASE__ || 'http://127.0.0.1:5000');
  const token = localStorage.getItem('token');

  function $(sel, root = document) { return root.querySelector(sel); }
  function $all(sel, root = document) { return Array.from(root.querySelectorAll(sel)); }

  async function fetchChildren() {
    try {
      const res = await fetch(`${API_BASE}/workers/children/all`, {
        headers: token ? { 'Authorization': 'Bearer ' + token } : {}
      });
      if (!res.ok) return [];
      const data = await res.json().catch(() => null);
      return data && Array.isArray(data.children) ? data.children : [];
    } catch (e) {
      console.error('Failed to fetch children', e);
      return [];
    }
  }

  function formatRelativeTime(_) { return 'Not updated'; }

  function renderChildren(rows) {
    const tbody = $('#children-table-body');
    if (!tbody) return;
    if (!rows || rows.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" class="empty">No children records</td></tr>`;
      return;
    }
    const html = rows.map(child => {
      const name = escapeHtml(child.name || 'Unnamed');
      const parent = escapeHtml(child.parent_name || '—');
      const next = escapeHtml(child.next_vaccine || 'Not scheduled');
      const status = (child.vaccination_status || 'upcoming');
      const completed = Number(child.completed_count) || 0;
      const total = Number(child.total_count) || 0;
      const progress = total > 0 ? Math.round((completed/total)*100) : 0;
      const updated = child.updated_at ? formatRelativeTime(child.updated_at) : '—';
      return `
        <tr class="status-row status-${status}">
          <td>
            <div class="child-cell">
              <span class="child-name">${name}</span>
              <span class="child-meta">${parent}</span>
            </div>
          </td>
          <td><span class="status-pill status-${status}">${escapeHtml(status)}</span></td>
          <td>${next}</td>
          <td>
            <div class="table-progress">
              <div class="table-progress-track"><span style="width: ${progress}%;"></span></div>
              <small>${completed}/${total || '?'}</small>
            </div>
          </td>
          <td>${updated}</td>
          <td>
            <button class="icon-btn" data-id="${escapeHtml(String(child.id||''))}" data-action="view">View</button>
            <button class="btn btn-primary btn-small" data-id="${escapeHtml(String(child.id||''))}" data-action="update">Update</button>
          </td>
        </tr>`;
    }).join('');
    tbody.innerHTML = html;
  }

  function updateStats(children) {
    $('#total-children').textContent = children.length || 0;
    const completed = children.filter(c => (c.vaccination_status||'').toLowerCase() === 'completed').length;
    const missed = children.filter(c => ['missed','overdue'].includes((c.vaccination_status||'').toLowerCase())).length;
    const upcoming = children.length - completed - missed;
    $('#completed-vaccines').textContent = completed;
    $('#upcoming-vaccines').textContent = upcoming;
    $('#missed-vaccines').textContent = missed;
  }

  function escapeHtml(str){
    return String(str||'')
      .replace(/&/g,'&amp;')
      .replace(/</g,'&lt;')
      .replace(/>/g,'&gt;')
      .replace(/"/g,'&quot;')
      .replace(/'/g,'&#039;');
  }

  async function init() {
    // event wiring
    const search = $('#search-input');
    if (search) search.addEventListener('input', () => { /* simple client-side filtering could go here */ });
    $all('.filter-btn').forEach(btn => btn.addEventListener('click', (ev) => {
      $all('.filter-btn').forEach(b => b.classList.remove('active'));
      ev.currentTarget.classList.add('active');
      // we could apply filter logic here; for now re-fetch
      loadAndRender();
    }));

    // delegate actions from table
    const table = document.getElementById('children-table');
    if (table) table.addEventListener('click', (e) => {
      const btn = e.target.closest('button[data-action]');
      if (!btn) return;
      const id = btn.getAttribute('data-id');
      const action = btn.getAttribute('data-action');
      if (action === 'view') {
        // navigate to child details
        localStorage.setItem('child_id', id);
        window.location.href = 'child-details.html';
      } else if (action === 'update') {
        localStorage.setItem('child_id', id);
        window.location.href = 'update-vaccination.html';
      }
    });

    // initial load
    await loadAndRender();
  }

  async function loadAndRender(){
    const children = await fetchChildren();
    renderChildren(children);
    updateStats(children);
  }

  // expose a single global handle for debugging (optional)
  window.AnganwadiDashboard = window.AnganwadiDashboard || { init };
  document.addEventListener('DOMContentLoaded', () => { window.AnganwadiDashboard.init(); });

})();
