// Chrome Dino Game Implementation
// Author: Implementation Agent
// -------------------------------------------------

const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d');
const scoreEl = document.getElementById('score');
const messageEl = document.getElementById('message');

const GAME_WIDTH = canvas.width;
const GAME_HEIGHT = canvas.height;
const GROUND_Y = GAME_HEIGHT - 20; // ground line

// Dino properties
const dino = {
    x: 50,
    y: GROUND_Y - 40, // will be updated each frame
    width: 40,
    height: 40,
    vy: 0,
    jumpStrength: -12,
    gravity: 0.6,
    isJumping: false,
    color: '#555'
};

let obstacles = [];
let obstacleTimer = 0;
const obstacleInterval = 1500; // ms between obstacles
let lastTime = 0;
let gameOver = false;
let score = 0;

function resetGame() {
    dino.y = GROUND_Y - dino.height;
    dino.vy = 0;
    dino.isJumping = false;
    obstacles = [];
    obstacleTimer = 0;
    lastTime = 0;
    gameOver = false;
    score = 0;
    scoreEl.textContent = score;
    messageEl.style.display = 'none';
    requestAnimationFrame(gameLoop);
}

function spawnObstacle() {
    const height = 30 + Math.random() * 30; // 30-60px
    const obstacle = {
        x: GAME_WIDTH,
        y: GROUND_Y - height,
        width: 20,
        height: height,
        speed: 6,
        color: '#228B22'
    };
    obstacles.push(obstacle);
}

function update(deltaTime) {
    // Dino physics
    if (dino.isJumping) {
        dino.vy += dino.gravity;
        dino.y += dino.vy;
        if (dino.y >= GROUND_Y - dino.height) {
            dino.y = GROUND_Y - dino.height;
            dino.isJumping = false;
            dino.vy = 0;
        }
    }

    // Obstacles movement
    obstacleTimer += deltaTime;
    if (obstacleTimer > obstacleInterval) {
        spawnObstacle();
        obstacleTimer = 0;
    }
    obstacles.forEach(ob => {
        ob.x -= ob.speed;
    });
    // Remove off‑screen obstacles and increase score
    obstacles = obstacles.filter(ob => {
        if (ob.x + ob.width < 0) {
            score++;
            scoreEl.textContent = score;
            return false;
        }
        return true;
    });

    // Collision detection
    for (let ob of obstacles) {
        if (rectIntersect(dino, ob)) {
            gameOver = true;
            break;
        }
    }
}

function rectIntersect(a, b) {
    return a.x < b.x + b.width &&
           a.x + a.width > b.x &&
           a.y < b.y + b.height &&
           a.y + a.height > b.y;
}

function draw() {
    // Clear canvas
    ctx.clearRect(0, 0, GAME_WIDTH, GAME_HEIGHT);

    // Ground line
    ctx.fillStyle = '#999';
    ctx.fillRect(0, GROUND_Y, GAME_WIDTH, 2);

    // Draw dino
    ctx.fillStyle = dino.color;
    ctx.fillRect(dino.x, dino.y, dino.width, dino.height);

    // Draw obstacles
    obstacles.forEach(ob => {
        ctx.fillStyle = ob.color;
        ctx.fillRect(ob.x, ob.y, ob.width, ob.height);
    });
}

function gameLoop(timestamp) {
    if (!lastTime) lastTime = timestamp;
    const deltaTime = timestamp - lastTime;
    lastTime = timestamp;

    if (!gameOver) {
        update(deltaTime);
        draw();
        requestAnimationFrame(gameLoop);
    } else {
        // Game Over screen
        messageEl.textContent = 'Game Over! Press Space to Restart';
        messageEl.style.display = 'block';
    }
}

function handleInput(event) {
    if (event.type === 'keydown' && event.code !== 'Space') return;
    if (gameOver) {
        resetGame();
        return;
    }
    if (!dino.isJumping) {
        dino.isJumping = true;
        dino.vy = dino.jumpStrength;
    }
}

// Event listeners
window.addEventListener('keydown', handleInput);
window.addEventListener('mousedown', handleInput);

// Start the game
resetGame();