import { generateId, getHabits, saveHabits, getCompletions, saveCompletions } from './storage.js';
import { createHabit, filterHabits, getHabitStats, toggleCompletion } from './habits.js';
import { renderHabits, updateFilterButtons, openModal, closeModal, showToast } from './ui.js';

let state = {
    habits: [],
    completions: {},
    filter: 'all',
    pendingDelete: null
};

async function init() {
    state.habits = getHabits();
    state.completions = getCompletions();
    
    bindEvents();
    render();
}

function bindEvents() {
    document.getElementById('add-habit-btn').addEventListener('click', () => openModal());
    
    document.getElementById('habit-form').addEventListener('submit', handleHabitSubmit);
    
    document.querySelector('.modal-close').addEventListener('click', closeModal);
    document.querySelector('.modal-cancel').addEventListener('click', closeModal);
    
    document.getElementById('habit-modal').addEventListener('click', (e) => {
        if (e.target === e.currentTarget) closeModal();
    });
    
    document.getElementById('habits-list').addEventListener('click', handleHabitListClick);
    
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.addEventListener('click', () => setFilter(btn.dataset.filter));
        btn.addEventListener('keydown', handleFilterKeydown);
    });
    
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            const modal = document.getElementById('habit-modal');
            if (modal.open) closeModal();
        }
    });
}

function handleFilterKeydown(e) {
    const buttons = Array.from(document.querySelectorAll('.filter-btn'));
    const currentIndex = buttons.findIndex(btn => btn === e.target);
    let newIndex = currentIndex;
    
    switch (e.key) {
        case 'ArrowRight':
        case 'ArrowDown':
            e.preventDefault();
            newIndex = (currentIndex + 1) % buttons.length;
            break;
        case 'ArrowLeft':
        case 'ArrowUp':
            e.preventDefault();
            newIndex = (currentIndex - 1 + buttons.length) % buttons.length;
            break;
        case 'Home':
            e.preventDefault();
            newIndex = 0;
            break;
        case 'End':
            e.preventDefault();
            newIndex = buttons.length - 1;
            break;
        default:
            return;
    }
    
    buttons[newIndex].focus();
    buttons[newIndex].click();
}

function setFilter(filter) {
    state.filter = filter;
    render();
}

function handleHabitListClick(e) {
    const toggleBtn = e.target.closest('.grid-cell:not(.future):not([disabled])');
    const editBtn = e.target.closest('.edit-btn');
    const deleteBtn = e.target.closest('.delete-btn');
    
    if (toggleBtn) {
        const habitId = toggleBtn.dataset.habitId;
        const date = toggleBtn.dataset.date;
        handleToggleCompletion(habitId, date);
    } else if (editBtn) {
        const habitId = editBtn.dataset.habitId;
        const habit = state.habits.find(h => h.id === habitId);
        if (habit) openModal(habit);
    } else if (deleteBtn) {
        const habitId = deleteBtn.dataset.habitId;
        const habit = state.habits.find(h => h.id === habitId);
        if (habit) handleDeleteHabit(habit);
    }
}

async function handleToggleCompletion(habitId, date) {
    const habit = state.habits.find(h => h.id === habitId);
    if (!habit) return;

    const originalCompletions = state.completions[habitId];
    const newCompletionsForHabit = toggleCompletion(habitId, state.completions, date);

    state.completions[habitId] = newCompletionsForHabit;

    try {
        saveCompletions(state.completions);
        render();
    } catch (error) {
        // Revert to original on save failure
        state.completions[habitId] = originalCompletions;
        showToast('Failed to save. Please try again.');
    }
}

function handleHabitSubmit(e) {
    e.preventDefault();
    
    const form = e.target;
    const nameInput = document.getElementById('habit-name');
    const frequencyInput = document.getElementById('habit-frequency');
    const colorInput = form.querySelector('input[name="color"]:checked');
    const idInput = document.getElementById('habit-id');
    
    const name = nameInput.value.trim();
    if (!name) {
        nameInput.setAttribute('aria-invalid', 'true');
        nameInput.focus();
        return;
    }
    nameInput.removeAttribute('aria-invalid');
    
    const frequency = parseInt(frequencyInput.value, 10);
    const color = colorInput.value;
    const id = idInput.value;
    
    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.textContent;
    submitBtn.disabled = true;
    submitBtn.textContent = 'Saving...';
    
    try {
        if (id) {
            const habitIndex = state.habits.findIndex(h => h.id === id);
            if (habitIndex !== -1) {
                state.habits[habitIndex] = { ...state.habits[habitIndex], name, frequency, color };
                saveHabits(state.habits);
                showToast('Habit updated');
            }
        } else {
            const habit = createHabit(name, frequency, color);
            state.habits.unshift(habit);
            saveHabits(state.habits);
            showToast('Habit added');
        }
        closeModal();
        render();
    } catch (error) {
        showToast(error.message || 'Failed to save habit');
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = originalText;
    }
}

function handleDeleteHabit(habit) {
    state.pendingDelete = { habit, completions: state.completions[habit.id] };
    
    state.habits = state.habits.filter(h => h.id !== habit.id);
    delete state.completions[habit.id];
    
    try {
        saveHabits(state.habits);
        saveCompletions(state.completions);
        render();
        
        showToast(`Deleted "${habit.name}"`, 'Undo', () => {
            state.habits.unshift(state.pendingDelete.habit);
            state.completions[state.pendingDelete.habit.id] = state.pendingDelete.completions;
            saveHabits(state.habits);
            saveCompletions(state.completions);
            state.pendingDelete = null;
            render();
        });
    } catch (error) {
        state.habits.unshift(habit);
        state.completions[habit.id] = state.pendingDelete.completions;
        state.pendingDelete = null;
        showToast('Failed to delete habit');
        render();
    }
}

function render() {
    const filteredHabits = filterHabits(state.habits, state.filter, state.completions);
    const stats = getHabitStats(state.habits, state.completions);
    
    renderHabits(filteredHabits, state.completions, state.filter);
    updateFilterButtons(state.filter, stats);
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}
