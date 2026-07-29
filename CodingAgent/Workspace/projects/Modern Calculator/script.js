class Calculator {
    constructor() {
        this.display = document.getElementById('display');
        this.currentOperand = '0';
        this.previousOperand = '';
        this.operation = null;
        this.shouldResetScreen = false;
        this.init();
    }

    init() {
        const buttonsContainer = document.querySelector('.buttons');
        buttonsContainer.addEventListener('click', (e) => {
            const button = e.target.closest('.btn');
            if (!button) return;
            this.handleClick(button);
        });

        document.addEventListener('keydown', (e) => this.handleKeyboard(e));
    }

    handleClick(button) {
        if (button.dataset.value !== undefined) {
            this.inputNumber(button.dataset.value);
        } else if (button.dataset.action) {
            this.handleAction(button.dataset.action);
        }
        this.updateDisplay();
    }

    handleKeyboard(e) {
        if (e.key >= '0' && e.key <= '9') {
            this.inputNumber(e.key);
        } else if (e.key === '.') {
            this.inputNumber('.');
        } else if (e.key === '+' || e.key === '-' || e.key === '*' || e.key === '/') {
            const opMap = {'+': 'add', '-': 'subtract', '*': 'multiply', '/': 'divide'};
            this.handleAction(opMap[e.key]);
        } else if (e.key === 'Enter' || e.key === '=') {
            this.handleAction('equals');
        } else if (e.key === 'Escape' || e.key.toLowerCase() === 'c') {
            this.handleAction('clear');
        } else if (e.key === 'Backspace') {
            this.handleAction('delete');
        } else if (e.key === '%') {
            this.handleAction('percent');
        } else {
            return;
        }
        this.updateDisplay();
    }

    inputNumber(num) {
        if (this.shouldResetScreen) {
            this.currentOperand = '0';
            this.shouldResetScreen = false;
        }
        if (num === '.' && this.currentOperand.includes('.')) return;
        if (this.currentOperand === '0' && num !== '.') {
            this.currentOperand = num;
        } else {
            this.currentOperand += num;
        }
    }

    handleAction(action) {
        switch (action) {
            case 'clear':
                this.clear();
                break;
            case 'delete':
                this.delete();
                break;
            case 'percent':
                this.percent();
                break;
            case 'add':
            case 'subtract':
            case 'multiply':
            case 'divide':
                this.setOperation(action);
                break;
            case 'equals':
                this.evaluate();
                break;
        }
    }

    clear() {
        this.currentOperand = '0';
        this.previousOperand = '';
        this.operation = null;
        this.shouldResetScreen = false;
    }

    delete() {
        if (this.currentOperand.length === 1 || (this.currentOperand.length === 2 && this.currentOperand.startsWith('-'))) {
            this.currentOperand = '0';
        } else {
            this.currentOperand = this.currentOperand.slice(0, -1);
        }
    }

    percent() {
        const value = parseFloat(this.currentOperand);
        if (!isNaN(value)) {
            this.currentOperand = (value / 100).toString();
        }
    }

    setOperation(op) {
        if (this.operation !== null && !this.shouldResetScreen) {
            this.evaluate();
        }
        this.operation = op;
        this.previousOperand = this.currentOperand;
        this.shouldResetScreen = true;
    }

    evaluate() {
        if (this.operation === null || this.shouldResetScreen) return;

        const prev = parseFloat(this.previousOperand);
        const current = parseFloat(this.currentOperand);

        if (isNaN(prev) || isNaN(current)) return;

        let result;
        switch (this.operation) {
            case 'add':
                result = prev + current;
                break;
            case 'subtract':
                result = prev - current;
                break;
            case 'multiply':
                result = prev * current;
                break;
            case 'divide':
                result = current !== 0 ? prev / current : 'Error';
                break;
        }

        this.currentOperand = result === 'Error' ? 'Error' : this.formatResult(result);
        this.operation = null;
        this.previousOperand = '';
        this.shouldResetScreen = true;
    }

    formatResult(num) {
        const str = num.toString();
        if (str.includes('e') || str.length > 12) {
            return parseFloat(num.toPrecision(10)).toString();
        }
        return str;
    }

    updateDisplay() {
        if (this.currentOperand === 'Error') {
            this.display.textContent = 'Error';
            this.display.style.color = '#ff6b6b';
        } else {
            this.display.textContent = this.formatDisplay(this.currentOperand);
            this.display.style.color = '';
        }
    }

    formatDisplay(num) {
        const [int, dec] = num.split('.');
        const formattedInt = int.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
        return dec !== undefined ? `${formattedInt}.${dec}` : formattedInt;
    }
}

document.addEventListener('DOMContentLoaded', () => new Calculator());