'use strict';

const BOARD_SIZE = 100;

const SNAKES = {
    16: 6, 47: 26, 49: 11, 56: 53, 62: 19, 64: 60, 87: 24, 93: 73, 95: 75, 98: 78
};

const LADDERS = {
    1: 38, 4: 14, 9: 31, 21: 42, 28: 84, 36: 44, 51: 67, 71: 91, 80: 100
};

const PLAYER_COLORS = ['#3498DB', '#E74C3C', '#F39C12', '#27AE60'];
const PLAYER_NAMES = ['Player 1', 'Player 2', 'Player 3', 'Player 4'];

const PLAYER_CONFIG = {
    startPosition: 1,
    winPosition: 100
};

class Player {
    constructor(id, name, color) {
        this.id = id;
        this.name = name;
        this.color = color;
        this.position = 0;
        this.tokenElement = null;
    }

    updatePosition(newPosition) {
        this.position = newPosition;
        if (this.tokenElement) {
            this.tokenElement.setAttribute('aria-label', `${this.name} at cell ${newPosition}`);
        }
    }

    getState() {
        return {
            id: this.id,
            name: this.name,
            color: this.color,
            position: this.position
        };
    }

    createTokenElement() {
        const token = document.createElement('div');
        token.className = 'player-token';
        token.style.background = this.color;
        token.textContent = this.name.charAt(0);
        token.setAttribute('aria-label', `${this.name} at start`);
        this.tokenElement = token;
        return token;
    }
}

class PlayerManager {
    constructor(players = []) {
        this.players = players;
        this.currentPlayerIndex = 0;
    }

    getCurrentPlayer() {
        return this.players[this.currentPlayerIndex];
    }

    advanceTurn(extraTurn = false) {
        if (!extraTurn) {
            this.currentPlayerIndex = (this.currentPlayerIndex + 1) % this.players.length;
        }
        return this.getCurrentPlayer();
    }

    getAllPlayers() {
        return this.players.map(p => p.getState());
    }

    getPlayerCount() {
        return this.players.length;
    }

    reset() {
        this.currentPlayerIndex = 0;
        this.players.forEach(player => {
            player.updatePosition(0);
        });
    }
}

class GameState {
    constructor(playerManager) {
        this.playerManager = playerManager;
        this.turnNumber = 0;
        this.phase = 'reset'; // 'reset' | 'playing' | 'won'
        this.winner = null;
    }

    startGame() {
        this.turnNumber = 1;
        this.phase = 'playing';
        this.winner = null;
    }

    getCurrentPlayer() {
        return this.playerManager.getCurrentPlayer();
    }

    advanceTurn(extraTurn = false) {
        if (!extraTurn) {
            this.turnNumber++;
        }
        return this.playerManager.advanceTurn(extraTurn);
    }

    setWon(player) {
        this.phase = 'won';
        this.winner = player;
    }

    reset() {
        this.turnNumber = 0;
        this.phase = 'reset';
        this.winner = null;
        this.playerManager.reset();
    }

    getState() {
        return {
            currentPlayer: this.getCurrentPlayer()?.getState() || null,
            turnNumber: this.turnNumber,
            phase: this.phase,
            winner: this.winner?.getState() || null,
            playerCount: this.playerManager.getPlayerCount()
        };
    }

    isPlaying() {
        return this.phase === 'playing';
    }
}

window.Player = Player;
window.PlayerManager = PlayerManager;
window.GameState = GameState;
window.movePlayer = movePlayer;

let playerManager = null;
let gameState = null;
let isRolling = false;
let cellElements = [];

const board = document.getElementById('board');
const diceBtn = document.getElementById('dice-btn');
const diceValue = document.getElementById('dice-value');
const currentPlayerName = document.getElementById('current-player-name');
const currentPlayerToken = document.getElementById('current-player-token');
const playerList = document.getElementById('player-list');
const resetBtn = document.getElementById('reset-btn');
const winnerModal = document.getElementById('winner-modal');
const winnerName = document.getElementById('winner-name');
const winnerToken = document.getElementById('winner-token');
const playAgainBtn = document.getElementById('play-again-btn');
const turnNumberEl = document.getElementById('turn-number');

function createBoard() {
    board.innerHTML = '';
    cellElements = [];

    for (let row = 9; row >= 0; row--) {
        const cellsInRow = [];
        for (let col = 0; col < 10; col++) {
            let cellNum;
            if ((9 - row) % 2 === 0) {
                cellNum = row * 10 + col + 1;
            } else {
                cellNum = row * 10 + (9 - col) + 1;
            }
            cellsInRow.push(cellNum);
        }

        cellsInRow.forEach(cellNum => {
            const cell = document.createElement('div');
            cell.className = 'cell';
            cell.dataset.cell = cellNum;
            cell.setAttribute('role', 'gridcell');
            cell.setAttribute('aria-label', `Cell ${cellNum}${SNAKES[cellNum] ? `, Snake to ${SNAKES[cellNum]}` : ''}${LADDERS[cellNum] ? `, Ladder to ${LADDERS[cellNum]}` : ''}`);

            const number = document.createElement('span');
            number.className = 'cell-number';
            number.textContent = cellNum;
            cell.appendChild(number);

            const tokensContainer = document.createElement('div');
            tokensContainer.className = 'tokens';
            cell.appendChild(tokensContainer);

            if (SNAKES[cellNum]) {
                cell.classList.add('snake', 'special');
            } else if (LADDERS[cellNum]) {
                cell.classList.add('ladder', 'special');
            }

            board.appendChild(cell);
            cellElements[cellNum] = cell;
        });
    }
}

function initPlayers(count = 2) {
    const players = [];
    for (let i = 0; i < count; i++) {
        players.push(new Player(i, PLAYER_NAMES[i], PLAYER_COLORS[i]));
    }
    playerManager = new PlayerManager(players);
    gameState = new GameState(playerManager);
    gameState.startGame();
}

function createPlayerTokens() {
    playerManager.players.forEach(player => {
        const token = player.createTokenElement();
        const startCell = cellElements[PLAYER_CONFIG.startPosition];
        if (startCell) {
            const tokensContainer = startCell.querySelector('.tokens');
            tokensContainer.appendChild(token);
        }
    });
}

function renderPlayerList() {
    playerList.innerHTML = '';
    playerManager.players.forEach((player, index) => {
        const item = document.createElement('div');
        item.className = `player-item ${index === playerManager.currentPlayerIndex ? 'current-turn' : ''} player-${index + 1}`;
        item.setAttribute('role', 'listitem');

        const tokenDisplay = document.createElement('div');
        tokenDisplay.className = 'player-token-display';
        tokenDisplay.style.background = player.color;
        tokenDisplay.textContent = player.name.charAt(0);

        const info = document.createElement('div');
        info.className = 'player-info';

        const nameDisplay = document.createElement('div');
        nameDisplay.className = 'player-name-display';
        nameDisplay.textContent = player.name;

        const positionDisplay = document.createElement('div');
        positionDisplay.className = 'player-position';
        positionDisplay.textContent = player.position === 0 ? 'Start' : `Cell ${player.position}`;

        info.appendChild(nameDisplay);
        info.appendChild(positionDisplay);
        item.appendChild(tokenDisplay);
        item.appendChild(info);
        playerList.appendChild(item);
    });

    // Update turn number display
    if (turnNumberEl) {
        turnNumberEl.textContent = gameState.turnNumber;
    }
}

function updateTurnIndicator() {
    const player = gameState.getCurrentPlayer();
    currentPlayerName.textContent = player.name;
    currentPlayerToken.style.background = player.color;

    if (turnNumberEl) {
        turnNumberEl.textContent = gameState.turnNumber;
    }
}

function rollDice() {
    return Math.floor(Math.random() * 6) + 1;
}

function animateDiceRoll(finalValue) {
    return new Promise(resolve => {
        diceBtn.classList.add('rolling');
        diceBtn.disabled = true;
        isRolling = true;

        let iterations = 0;
        const maxIterations = 10;
        const interval = setInterval(() => {
            diceValue.textContent = Math.floor(Math.random() * 6) + 1;
            iterations++;
            if (iterations >= maxIterations) {
                clearInterval(interval);
                diceValue.textContent = finalValue;
                diceBtn.classList.remove('rolling');
                isRolling = false;
                resolve();
            }
        }, 50);
    });
}

/**
 * Pure function to calculate player movement without side effects.
 * @param {Object} player - Player object with position property
 * @param {number} diceRoll - Dice roll value (1-6)
 * @param {Object} board - Board configuration { BOARD_SIZE, SNAKES, LADDERS }
 * @returns {Object} { position: number, events: string[] }
 */
function movePlayer(player, diceRoll, board) {
    const { BOARD_SIZE, SNAKES, LADDERS } = board;
    let newPosition = player.position + diceRoll;
    const events = [];

    // Prevent overshooting cell 100
    if (newPosition > BOARD_SIZE) {
        return { position: player.position, events: ['overshoot'] };
    }

    newPosition = player.position + diceRoll;

    // Handle chained snake/ladder transitions
    let currentPos = newPosition;
    let hasTransition = true;
    let safetyCounter = 0;
    const maxTransitions = 10; // Prevent infinite loops

    while (hasTransition && safetyCounter < maxTransitions) {
        hasTransition = false;
        
        if (SNAKES[currentPos]) {
            currentPos = SNAKES[currentPos];
            events.push('snake');
            hasTransition = true;
        } else if (LADDERS[currentPos]) {
            currentPos = LADDERS[currentPos];
            events.push('ladder');
            hasTransition = true;
        }
        safetyCounter++;
    }

    return { position: currentPos, events };
}

function moveToken(player, fromCell, toCell, isSnake, isLadder) {
    return new Promise(resolve => {
        const token = player.tokenElement;
        const fromElement = cellElements[fromCell];
        const toElement = cellElements[toCell];

        if (fromElement) {
            const fromTokens = fromElement.querySelector('.tokens');
            fromTokens.removeChild(token);
        }

        token.classList.remove('snake-bite', 'ladder-climb');
        if (isSnake) token.classList.add('snake-bite');
        else if (isLadder) token.classList.add('ladder-climb');
        else token.classList.add('moving');

        const toTokens = toElement.querySelector('.tokens');
        toTokens.appendChild(token);

        setTimeout(() => {
            token.classList.remove('moving', 'snake-bite', 'ladder-climb');
            resolve();
        }, isSnake || isLadder ? 600 : 300);
    });
}

async function handlePlayerMove(player, diceRoll) {
    const boardConfig = { BOARD_SIZE, SNAKES, LADDERS };
    const result = movePlayer(player, diceRoll, boardConfig);

    if (result.events.includes('overshoot')) {
        announce(`${player.name} rolled ${diceRoll}, but needs exactly ${BOARD_SIZE - player.position} to win. Turn skipped.`);
        return false;
    }

    // Animate step-by-step movement along the path
    let currentPos = player.position;
    const steps = [];
    for (let i = 1; i <= diceRoll; i++) {
        steps.push(currentPos + i);
    }

    for (const step of steps) {
        await moveToken(player, step - 1, step, false, false);
        await new Promise(r => setTimeout(r, 150));
    }

    // Animate snake/ladder transitions if any
    let lastPos = player.position + diceRoll;
    for (const event of result.events) {
        if (event === 'snake') {
            const snakeTail = SNAKES[lastPos];
            announce(`${player.name} got bitten by a snake! Sliding from ${lastPos} to ${snakeTail}.`);
            await moveToken(player, lastPos, snakeTail, true, false);
            lastPos = snakeTail;
        } else if (event === 'ladder') {
            const ladderTop = LADDERS[lastPos];
            announce(`${player.name} climbed a ladder! Rising from ${lastPos} to ${ladderTop}.`);
            await moveToken(player, lastPos, ladderTop, false, true);
            lastPos = ladderTop;
        }
    }

    player.updatePosition(result.position);

    if (result.events.length === 0) {
        announce(`${player.name} moved to cell ${result.position}.`);
    }

    return true;
}

function checkWin(player) {
    return player.position === PLAYER_CONFIG.winPosition;
}

function showWinner(player) {
    winnerName.textContent = player.name;
    winnerName.style.color = player.color;
    winnerToken.style.background = player.color;
    winnerToken.textContent = player.name.charAt(0);
    winnerModal.hidden = false;
    diceBtn.disabled = true;
    gameState.setWon(player);
}

function nextTurn(extraTurn = false) {
    gameState.advanceTurn(extraTurn);
    updateTurnIndicator();
    renderPlayerList();
    diceBtn.disabled = false;
    diceBtn.focus();
}

function announce(message) {
    const announcement = document.createElement('div');
    announcement.setAttribute('role', 'status');
    announcement.setAttribute('aria-live', 'polite');
    announcement.style.position = 'absolute';
    announcement.style.left = '-9999px';
    announcement.textContent = message;
    document.body.appendChild(announcement);
    setTimeout(() => announcement.remove(), 1000);
}

async function handleDiceRoll() {
    if (isRolling || !gameState.isPlaying()) return;

    const player = gameState.getCurrentPlayer();
    const diceRoll = rollDice();

    announce(`${player.name} rolled a ${diceRoll}.`);
    await animateDiceRoll(diceRoll);

    const moved = await handlePlayerMove(player, diceRoll);
    renderPlayerList();

    if (checkWin(player)) {
        showWinner(player);
        return;
    }

    const extraTurn = diceRoll === 6;
    if (extraTurn) {
        announce(`${player.name} rolled a 6! Extra turn!`);
    }

    nextTurn(extraTurn);
}

function resetGame() {
    winnerModal.hidden = true;
    createBoard();
    initPlayers(2);
    createPlayerTokens();
    renderPlayerList();
    updateTurnIndicator();
    diceValue.textContent = '1';
    diceBtn.disabled = false;
    diceBtn.focus();
}

function handleKeyDown(e) {
    if (e.code === 'Space' && !isRolling && gameState.isPlaying()) {
        e.preventDefault();
        diceBtn.click();
    }
    if (e.code === 'Escape' && !winnerModal.hidden) {
        playAgainBtn.click();
    }
}

function init() {
    createBoard();
    initPlayers(2);
    createPlayerTokens();
    renderPlayerList();
    updateTurnIndicator();

    diceBtn.addEventListener('click', handleDiceRoll);
    resetBtn.addEventListener('click', resetGame);
    playAgainBtn.addEventListener('click', resetGame);
    document.addEventListener('keydown', handleKeyDown);
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}