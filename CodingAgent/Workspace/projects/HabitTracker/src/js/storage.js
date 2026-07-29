const STORAGE_KEYS = {
    HABITS: 'habit-tracker:habits',
    COMPLETIONS: 'habit-tracker:completions',
    SCHEMA_VERSION: 'habit-tracker:schema-version'
};

const CURRENT_SCHEMA_VERSION = 1;

function generateId() {
    return `${Date.now()}-${Math.random().toString(36).substring(2, 9)}`;
}

function getHabits() {
    try {
        const data = localStorage.getItem(STORAGE_KEYS.HABITS);
        if (!data) return [];
        const parsed = JSON.parse(data);
        if (!Array.isArray(parsed)) return [];
        return parsed.map(habit => ({
            ...habit,
            createdAt: habit.createdAt ? new Date(habit.createdAt).getTime() : Date.now()
        }));
    } catch (error) {
        console.error('Failed to load habits:', error);
        return [];
    }
}

function saveHabits(habits) {
    try {
        localStorage.setItem(STORAGE_KEYS.HABITS, JSON.stringify(habits));
        localStorage.setItem(STORAGE_KEYS.SCHEMA_VERSION, CURRENT_SCHEMA_VERSION.toString());
        return true;
    } catch (error) {
        if (error.name === 'QuotaExceededError') {
            throw new Error('Storage quota exceeded. Please delete some habits.');
        }
        console.error('Failed to save habits:', error);
        throw error;
    }
}

function getCompletions() {
    try {
        const data = localStorage.getItem(STORAGE_KEYS.COMPLETIONS);
        if (!data) return {};
        const parsed = JSON.parse(data);
        if (typeof parsed !== 'object' || parsed === null) return {};
        const completions = {};
        for (const [habitId, dates] of Object.entries(parsed)) {
            if (Array.isArray(dates)) {
                completions[habitId] = new Set(dates);
            }
        }
        return completions;
    } catch (error) {
        console.error('Failed to load completions:', error);
        return {};
    }
}

function saveCompletions(completions) {
    try {
        const serializable = {};
        for (const [habitId, dates] of Object.entries(completions)) {
            if (dates instanceof Set) {
                serializable[habitId] = Array.from(dates);
            }
        }
        localStorage.setItem(STORAGE_KEYS.COMPLETIONS, JSON.stringify(serializable));
        return true;
    } catch (error) {
        if (error.name === 'QuotaExceededError') {
            throw new Error('Storage quota exceeded.');
        }
        console.error('Failed to save completions:', error);
        throw error;
    }
}

function clearAllData() {
    try {
        localStorage.removeItem(STORAGE_KEYS.HABITS);
        localStorage.removeItem(STORAGE_KEYS.COMPLETIONS);
        localStorage.removeItem(STORAGE_KEYS.SCHEMA_VERSION);
        return true;
    } catch (error) {
        console.error('Failed to clear data:', error);
        return false;
    }
}

export {
    generateId,
    getHabits,
    saveHabits,
    getCompletions,
    saveCompletions,
    clearAllData
};
