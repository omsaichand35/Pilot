import { getWeeklyProgress, computeStreak, isCompletedToday, getLocalDateString, getWeekDates, getDayLabel } from './habits.js';

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function hexToRgb(hex) {
    const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
    return result ? `${parseInt(result[1], 16)}, ${parseInt(result[2], 16)}, ${parseInt(result[3], 16)}` : '59, 130, 246';
}

function renderWeeklyGrid(habit, completions) {
    const weekData = getWeeklyProgress(habit.id, completions);
    const habitColorRgb = hexToRgb(habit.color);
    
    return weekData.map((day, index) => {
        const classes = ['grid-cell'];
        if (day.completed) classes.push('completed');
        if (day.isToday) classes.push('today');
        if (day.isFuture) classes.push('future');
        
        const ariaLabel = `${getDayLabel(index)}, ${day.completed ? 'completed' : 'not completed'}`;
        const isInteractive = !day.isFuture;
        
        return `<button
            type="button"
            class="${classes.join(' ')}"
            style="--habit-color: ${escapeHtml(habit.color)}; --habit-color-rgb: ${habitColorRgb};"
            data-habit-id="${escapeHtml(habit.id)}"
            data-date="${escapeHtml(day.date)}"
            ${isInteractive ? '' : 'disabled'}
            aria-label="${escapeHtml(ariaLabel)}"
            aria-pressed="${day.completed}"
            role="gridcell"
            aria-rowindex="1"
            aria-colindex="${index + 1}"
            tabindex="${isInteractive ? '0' : '-1'}"
        >
            <span class="grid-cell-label">${getDayLabel(index)}</span>
            <time class="grid-cell-date" datetime="${escapeHtml(day.date)}">${day.date.split('-')[2]}</time>
        </button>`;
    }).join('');
}

function renderHabitCard(habit, completions) {
    const streak = computeStreak(habit.id, completions);
    const completedToday = isCompletedToday(habit.id, completions);
    const habitColorRgb = hexToRgb(habit.color);
    
    const todayStatus = completedToday ? 'completed today' : 'not completed today';
    const cardAriaLabel = `${habit.name}, streak ${streak} days, ${todayStatus}`;
    
    return `<article
        class="habit-card${completedToday ? ' completed-today' : ''}"
        data-habit-id="${escapeHtml(habit.id)}"
        style="--habit-color: ${escapeHtml(habit.color)}; --habit-color-rgb: ${habitColorRgb};"
        aria-label="${escapeHtml(cardAriaLabel)}"
    >
        <div class="habit-color-indicator" style="background-color: ${escapeHtml(habit.color)};" aria-hidden="true"></div>
        <h3 class="habit-name">${escapeHtml(habit.name)}</h3>
        <div class="habit-streak" aria-label="Current streak: ${streak} days">
            <span class="habit-streak-value">${streak}</span>
            <span aria-hidden="true">🔥</span>
        </div>
        <div class="habit-actions">
            <button type="button" class="btn btn-ghost edit-btn" data-habit-id="${escapeHtml(habit.id)}" aria-label="Edit ${escapeHtml(habit.name)}">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path></svg>
            </button>
            <button type="button" class="btn btn-danger delete-btn" data-habit-id="${escapeHtml(habit.id)}" aria-label="Delete ${escapeHtml(habit.name)}">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg>
            </button>
        </div>
        <div class="weekly-grid" role="grid" aria-label="Weekly progress for ${escapeHtml(habit.name)}" aria-rowcount="1" aria-colcount="7">
            ${renderWeeklyGrid(habit, completions)}
        </div>
    </article>`;
}

function renderHabits(habits, completions, filter) {
    const listEl = document.getElementById('habits-list');
    if (!listEl) return;
    
    if (habits.length === 0) {
        listEl.innerHTML = `
            <div class="empty-state" role="status">
                <svg class="empty-state-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
                    <path d="M9 11l3 3L22 4"></path><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h7"></path>
                </svg>
                <h2 class="empty-state-title">No habits yet</h2>
                <p class="empty-state-text">Start building better habits by adding your first one.</p>
                <button type="button" class="btn btn-primary" id="empty-state-add-btn">Add Habit</button>
            </div>
        `;
        document.getElementById('empty-state-add-btn')?.addEventListener('click', () => openModal());
        return;
    }
    
    listEl.innerHTML = `<div class="habits-list" role="list">${habits.map(h => renderHabitCard(h, completions)).join('')}</div>`;
}

function updateFilterButtons(activeFilter, stats) {
    document.querySelectorAll('.filter-btn').forEach(btn => {
        const filter = btn.dataset.filter;
        const isActive = filter === activeFilter;
        btn.classList.toggle('active', isActive);
        btn.setAttribute('aria-selected', isActive);
        
        let count = 0;
        if (filter === 'all') count = stats.total;
        else if (filter === 'active') count = stats.active;
        else if (filter === 'completed') count = stats.completed;
        
        let countEl = btn.querySelector('.filter-count');
        if (!countEl) {
            countEl = document.createElement('span');
            countEl.className = 'filter-count';
            btn.appendChild(countEl);
        }
        countEl.textContent = count;
    });
}

function openModal(habit = null) {
    const modal = document.getElementById('habit-modal');
    const form = document.getElementById('habit-form');
    const titleEl = document.getElementById('modal-title');
    const idInput = document.getElementById('habit-id');
    const nameInput = document.getElementById('habit-name');
    const frequencyInput = document.getElementById('habit-frequency');
    
    form.reset();
    nameInput.removeAttribute('aria-invalid');
    
    if (habit) {
        titleEl.textContent = 'Edit Habit';
        idInput.value = habit.id;
        nameInput.value = habit.name;
        frequencyInput.value = habit.frequency;
        const editColorInput = document.querySelector(`input[name="color"][value="${habit.color}"]`);
        if (editColorInput) editColorInput.checked = true;
    } else {
        titleEl.textContent = 'Add Habit';
        idInput.value = '';
        frequencyInput.value = 7;
        const defaultColorInput = document.querySelector('input[name="color"][value="#3b82f6"]');
        if (defaultColorInput) defaultColorInput.checked = true;
    }
    
    modal.showModal();
    nameInput.focus();
    
    const handleClose = (e) => {
        if (e.target === modal || e.key === 'Escape') {
            closeModal();
        }
    };
    
    modal.addEventListener('click', handleClose, { once: true });
    modal.addEventListener('keydown', handleClose);
    
    modal._closeHandler = handleClose;
}

function closeModal() {
    const modal = document.getElementById('habit-modal');
    modal.close();
    if (modal._closeHandler) {
        modal.removeEventListener('keydown', modal._closeHandler);
    }
}

function showToast(message, actionLabel = null, actionCallback = null) {
    const container = document.getElementById('toast-container');
    if (!container) return;
    
    const existingToasts = container.querySelectorAll('.toast');
    if (existingToasts.length >= 3) {
        existingToasts[0].classList.add('hiding');
        setTimeout(() => existingToasts[0].remove(), 150);
    }
    
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `
        <span class="toast-message">${escapeHtml(message)}</span>
        ${actionLabel && actionCallback ? `<button type="button" class="toast-action">${escapeHtml(actionLabel)}</button>` : ''}
    `;
    
    if (actionLabel && actionCallback) {
        toast.querySelector('.toast-action').addEventListener('click', () => {
            actionCallback();
            toast.classList.add('hiding');
            setTimeout(() => toast.remove(), 150);
        });
    }
    
    container.appendChild(toast);
    
    setTimeout(() => {
        if (toast.parentElement) {
            toast.classList.add('hiding');
            setTimeout(() => toast.remove(), 150);
        }
    }, 4000);
}

export {
    renderHabits,
    updateFilterButtons,
    openModal,
    closeModal,
    showToast,
    escapeHtml
};
