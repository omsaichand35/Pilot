const HABIT_COLORS = [
    '#3b82f6',
    '#10b981',
    '#f59e0b',
    '#ef4444',
    '#8b5cf6',
    '#ec4899'
];

function getLocalDateString(date = new Date()) {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
}

function getWeekDates(referenceDate = new Date()) {
    const date = new Date(referenceDate);
    const day = date.getDay();
    const mondayOffset = day === 0 ? -6 : 1 - day;
    const monday = new Date(date);
    monday.setDate(date.getDate() + mondayOffset);
    
    const dates = [];
    for (let i = 0; i < 7; i++) {
        const d = new Date(monday);
        d.setDate(monday.getDate() + i);
        dates.push(getLocalDateString(d));
    }
    return dates;
}

function getDayLabel(dayIndex) {
    const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
    return days[dayIndex];
}

function createHabit(name, frequency = 7, color = HABIT_COLORS[0]) {
    const trimmedName = name.trim();
    if (!trimmedName) {
        throw new Error('Habit name is required');
    }
    if (trimmedName.length > 50) {
        throw new Error('Habit name must be 50 characters or less');
    }
    const freq = Math.max(1, Math.min(7, Math.floor(frequency)));
    const validColor = HABIT_COLORS.includes(color) ? color : HABIT_COLORS[0];
    
    return {
        id: `${Date.now()}-${Math.random().toString(36).substring(2, 9)}`,
        name: trimmedName,
        frequency: freq,
        color: validColor,
        createdAt: Date.now()
    };
}

function isCompletedToday(habitId, completions) {
    const today = getLocalDateString();
    const habitCompletions = completions[habitId];
    return habitCompletions instanceof Set && habitCompletions.has(today);
}

function toggleCompletion(habitId, completions, date = null) {
    const targetDate = date || getLocalDateString();
    const habitCompletions = completions[habitId] || new Set();
    const newCompletions = new Set(habitCompletions);

    if (newCompletions.has(targetDate)) {
        newCompletions.delete(targetDate);
    } else {
        newCompletions.add(targetDate);
    }

    return newCompletions;
}

function getWeeklyProgress(habitId, completions) {
    const weekDates = getWeekDates();
    const habitCompletions = completions[habitId] || new Set();
    const today = getLocalDateString();
    
    return weekDates.map((date, index) => ({
        date,
        dayIndex: index,
        isToday: date === today,
        isFuture: date > today,
        completed: habitCompletions.has(date)
    }));
}

function computeStreak(habitId, completions) {
    const habitCompletions = completions[habitId] || new Set();
    if (habitCompletions.size === 0) return 0;
    
    let streak = 0;
    const today = getLocalDateString();
    let checkDate = new Date(today);
    
    const yesterday = new Date(checkDate);
    yesterday.setDate(yesterday.getDate() - 1);
    const yesterdayStr = getLocalDateString(yesterday);
    
    const todayCompleted = habitCompletions.has(today);
    const yesterdayCompleted = habitCompletions.has(yesterdayStr);
    
    if (!todayCompleted && !yesterdayCompleted) {
        return 0;
    }
    
    while (true) {
        const dateStr = getLocalDateString(checkDate);
        if (habitCompletions.has(dateStr)) {
            streak++;
            checkDate.setDate(checkDate.getDate() - 1);
        } else {
            break;
        }
    }
    
    return streak;
}

function filterHabits(habits, filter, completions) {
    const today = getLocalDateString();
    
    switch (filter) {
        case 'active':
            return habits.filter(habit => {
                const habitCompletions = completions[habit.id] || new Set();
                return !habitCompletions.has(today);
            });
        case 'completed':
            return habits.filter(habit => {
                const habitCompletions = completions[habit.id] || new Set();
                return habitCompletions.has(today);
            });
        case 'all':
        default:
            return habits;
    }
}

function getHabitStats(habits, completions) {
    const today = getLocalDateString();
    let active = 0;
    let completed = 0;
    
    for (const habit of habits) {
        const habitCompletions = completions[habit.id] || new Set();
        if (habitCompletions.has(today)) {
            completed++;
        } else {
            active++;
        }
    }
    
    return { total: habits.length, active, completed };
}

export {
    createHabit,
    isCompletedToday,
    toggleCompletion,
    getWeeklyProgress,
    computeStreak,
    filterHabits,
    getHabitStats,
    getLocalDateString,
    getWeekDates,
    getDayLabel,
    HABIT_COLORS
};
