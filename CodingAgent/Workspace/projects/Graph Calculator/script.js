const canvas = document.getElementById('graphCanvas');
const ctx = canvas.getContext('2d');
const tooltip = document.getElementById('tooltip');

const FUNCTION_COLORS = [
  '#f97583', '#79c0ff', '#d2a8ff', '#ffa657', '#7ee787'
];

const functions = [
  { expr: 'sin(x)', color: FUNCTION_COLORS[0], enabled: true },
  { expr: 'x^2', color: FUNCTION_COLORS[1], enabled: true }
];

const view = { xMin: -10, xMax: 10, yMin: -10, yMax: 10 };

let isPanning = false;
let lastMouse = { x: 0, y: 0 };
let hoverPoint = null;

function resizeCanvas() {
  const wrapper = canvas.parentElement;
  const dpr = window.devicePixelRatio || 1;
  canvas.width = wrapper.clientWidth * dpr;
  canvas.height = wrapper.clientHeight * dpr;
  ctx.scale(dpr, dpr);
  canvas.style.width = wrapper.clientWidth + 'px';
  canvas.style.height = wrapper.clientHeight + 'px';
  draw();
}

function worldToScreen(x, y) {
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  const sx = ((x - view.xMin) / (view.xMax - view.xMin)) * width;
  const sy = height - ((y - view.yMin) / (view.yMax - view.yMin)) * height;
  return { x: sx, y: sy };
}

function screenToWorld(sx, sy) {
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  const x = view.xMin + (sx / width) * (view.xMax - view.xMin);
  const y = view.yMax - (sy / height) * (view.yMax - view.yMin);
  return { x, y };
}

function evaluateExpression(expr, x) {
  try {
    let safeExpr = expr
      .replace(/\^/g, '**')
      .replace(/sin\(/g, 'Math.sin(')
      .replace(/cos\(/g, 'Math.cos(')
      .replace(/tan\(/g, 'Math.tan(')
      .replace(/asin\(/g, 'Math.asin(')
      .replace(/acos\(/g, 'Math.acos(')
      .replace(/atan\(/g, 'Math.atan(')
      .replace(/sqrt\(/g, 'Math.sqrt(')
      .replace(/log\(/g, 'Math.log(')
      .replace(/ln\(/g, 'Math.log(')
      .replace(/exp\(/g, 'Math.exp(')
      .replace(/abs\(/g, 'Math.abs(')
      .replace(/PI/g, 'Math.PI')
      .replace(/E/g, 'Math.E');
    return new Function('x', `return ${safeExpr}`)(x);
  } catch {
    return NaN;
  }
}

function calculateStep(range) {
  const rawStep = range / 10;
  const magnitude = Math.pow(10, Math.floor(Math.log10(rawStep)));
  const normalized = rawStep / magnitude;
  let step;
  if (normalized < 1.5) step = 1;
  else if (normalized < 3) step = 2;
  else if (normalized < 7) step = 5;
  else step = 10;
  return step * magnitude;
}

function formatNumber(n) {
  if (Math.abs(n) < 0.001 || Math.abs(n) >= 10000) return n.toExponential(1);
  return Number(n.toFixed(2)).toString();
}

function drawGrid() {
  if (!document.getElementById('showGrid').checked) return;
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;

  ctx.strokeStyle = 'rgba(48,54,61,0.5)';
  ctx.lineWidth = 1;

  const xStep = calculateStep(view.xMax - view.xMin);
  const yStep = calculateStep(view.yMax - view.yMin);

  for (let x = Math.ceil(view.xMin / xStep) * xStep; x <= view.xMax; x += xStep) {
    const sx = worldToScreen(x, 0).x;
    ctx.beginPath();
    ctx.moveTo(sx, 0);
    ctx.lineTo(sx, height);
    ctx.stroke();
    if (document.getElementById('showLabels').checked) {
      ctx.fillStyle = 'var(--muted)';
      ctx.font = '10px monospace';
      ctx.textAlign = 'center';
      ctx.fillText(formatNumber(x), sx, height - 4);
    }
  }

  for (let y = Math.ceil(view.yMin / yStep) * yStep; y <= view.yMax; y += yStep) {
    const sy = worldToScreen(0, y).y;
    ctx.beginPath();
    ctx.moveTo(0, sy);
    ctx.lineTo(width, sy);
    ctx.stroke();
    if (document.getElementById('showLabels').checked) {
      ctx.fillStyle = 'var(--muted)';
      ctx.font = '10px monospace';
      ctx.textAlign = 'right';
      ctx.fillText(formatNumber(y), 4, sy + 3);
    }
  }
}

function drawAxes() {
  if (!document.getElementById('showAxes').checked) return;
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;

  ctx.strokeStyle = 'var(--border)';
  ctx.lineWidth = 1;

  const zeroX = worldToScreen(0, 0).x;
  const zeroY = worldToScreen(0, 0).y;

  if (zeroX >= 0 && zeroX <= width) {
    ctx.beginPath();
    ctx.moveTo(zeroX, 0);
    ctx.lineTo(zeroX, height);
    ctx.stroke();
  }
  if (zeroY >= 0 && zeroY <= height) {
    ctx.beginPath();
    ctx.moveTo(0, zeroY);
    ctx.lineTo(width, zeroY);
    ctx.stroke();
  }
}

function drawFunction(fn, index) {
  if (!fn.enabled) return;
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;

  ctx.strokeStyle = fn.color;
  ctx.lineWidth = 2;
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';

  ctx.beginPath();
  let started = false;
  const samples = Math.max(500, width);

  for (let i = 0; i <= samples; i++) {
    const x = view.xMin + (i / samples) * (view.xMax - view.xMin);
    const y = evaluateExpression(fn.expr, x);

    if (isFinite(y) && y >= view.yMin - 10 && y <= view.yMax + 10) {
      const { x: sx, y: sy } = worldToScreen(x, y);
      if (!started) {
        ctx.moveTo(sx, sy);
        started = true;
      } else {
        ctx.lineTo(sx, sy);
      }
    } else {
      started = false;
    }
  }
  ctx.stroke();
}

function drawHover() {
  if (!hoverPoint) return;
  const { x, y, fnIndex } = hoverPoint;
  const { x: sx, y: sy } = worldToScreen(x, y);

  ctx.fillStyle = functions[fnIndex].color;
  ctx.beginPath();
  ctx.arc(sx, sy, 5, 0, Math.PI * 2);
  ctx.fill();

  ctx.strokeStyle = 'white';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(sx, sy, 5, 0, Math.PI * 2);
  ctx.stroke();
}

function draw() {
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;

  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, width, height);

  drawGrid();
  drawAxes();

  functions.forEach((fn, i) => drawFunction(fn, i));
  drawHover();
}

function updateFunctionInputs() {
  const container = document.getElementById('functionInputs');
  container.innerHTML = '';
  functions.forEach((fn, i) => {
    const row = document.createElement('div');
    row.className = 'function-row';
    row.innerHTML = `
      <input type="text" value="${fn.expr}" data-index="${i}" placeholder="f(x) = ">
      <div class="color-indicator" style="background:${fn.color}"></div>
      <button data-index="${i}" title="Remove">×</button>
    `;
    container.appendChild(row);
  });
}

function findNearestPoint(mouseX, mouseY) {
  let best = null;
  let bestDist = Infinity;

  functions.forEach((fn, fnIndex) => {
    if (!fn.enabled) return;
    const samples = 500;
    for (let i = 0; i <= samples; i++) {
      const x = view.xMin + (i / samples) * (view.xMax - view.xMin);
      const y = evaluateExpression(fn.expr, x);
      if (!isFinite(y)) continue;
      const { x: sx, y: sy } = worldToScreen(x, y);
      const dist = Math.hypot(sx - mouseX, sy - mouseY);
      if (dist < bestDist && dist < 20) {
        bestDist = dist;
        best = { x, y, fnIndex };
      }
    }
  });
  return best;
}

canvas.addEventListener('mousedown', e => {
  if (e.button === 0) {
    isPanning = true;
    lastMouse = { x: e.clientX, y: e.clientY };
    canvas.style.cursor = 'grabbing';
  }
});

window.addEventListener('mousemove', e => {
  if (isPanning) {
    const dx = e.clientX - lastMouse.x;
    const dy = e.clientY - lastMouse.y;
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    const worldDx = (dx / width) * (view.xMax - view.xMin);
    const worldDy = (dy / height) * (view.yMax - view.yMin);
    view.xMin -= worldDx;
    view.xMax -= worldDx;
    view.yMin += worldDy;
    view.yMax += worldDy;
    lastMouse = { x: e.clientX, y: e.clientY };
    updateViewInputs();
    draw();
  } else {
    const rect = canvas.getBoundingClientRect();
    const mouseX = e.clientX - rect.left;
    const mouseY = e.clientY - rect.top;
    hoverPoint = findNearestPoint(mouseX, mouseY);
    if (hoverPoint) {
      tooltip.textContent = `x: ${hoverPoint.x.toFixed(3)}, y: ${hoverPoint.y.toFixed(3)}`;
      tooltip.style.left = (e.clientX + 15) + 'px';
      tooltip.style.top = (e.clientY - 30) + 'px';
      tooltip.classList.add('visible');
    } else {
      tooltip.classList.remove('visible');
    }
    draw();
  }
});

window.addEventListener('mouseup', () => {
  isPanning = false;
  canvas.style.cursor = 'grab';
});

canvas.addEventListener('wheel', e => {
  e.preventDefault();
  const rect = canvas.getBoundingClientRect();
  const mouseX = e.clientX - rect.left;
  const mouseY = e.clientY - rect.top;
  const worldBefore = screenToWorld(mouseX, mouseY);

  const zoomFactor = e.deltaY > 0 ? 1.1 : 0.9;
  const xRange = view.xMax - view.xMin;
  const yRange = view.yMax - view.yMin;

  view.xMin = worldBefore.x - (worldBefore.x - view.xMin) * zoomFactor;
  view.xMax = worldBefore.x + (view.xMax - worldBefore.x) * zoomFactor;
  view.yMin = worldBefore.y - (worldBefore.y - view.yMin) * zoomFactor;
  view.yMax = worldBefore.y + (view.yMax - worldBefore.y) * zoomFactor;

  updateViewInputs();
  draw();
}, { passive: false });

function updateViewInputs() {
  document.getElementById('xMin').value = view.xMin.toFixed(2);
  document.getElementById('xMax').value = view.xMax.toFixed(2);
  document.getElementById('yMin').value = view.yMin.toFixed(2);
  document.getElementById('yMax').value = view.yMax.toFixed(2);
}

document.getElementById('functionInputs').addEventListener('input', e => {
  if (e.target.tagName === 'INPUT') {
    const i = parseInt(e.target.dataset.index);
    functions[i].expr = e.target.value;
    draw();
  }
});

document.getElementById('functionInputs').addEventListener('click', e => {
  if (e.target.tagName === 'BUTTON') {
    const i = parseInt(e.target.dataset.index);
    if (functions.length > 1) {
      functions.splice(i, 1);
      updateFunctionInputs();
      draw();
    }
  }
});

document.getElementById('addFunction').addEventListener('click', () => {
  if (functions.length < 5) {
    functions.push({
      expr: '',
      color: FUNCTION_COLORS[functions.length % FUNCTION_COLORS.length],
      enabled: true
    });
    updateFunctionInputs();
  }
});

['xMin', 'xMax', 'yMin', 'yMax'].forEach(id => {
  document.getElementById(id).addEventListener('change', () => {
    view.xMin = parseFloat(document.getElementById('xMin').value);
    view.xMax = parseFloat(document.getElementById('xMax').value);
    view.yMin = parseFloat(document.getElementById('yMin').value);
    view.yMax = parseFloat(document.getElementById('yMax').value);
    draw();
  });
});

['showGrid', 'showAxes', 'showLabels'].forEach(id => {
  document.getElementById(id).addEventListener('change', draw);
});

document.getElementById('fitView').addEventListener('click', () => {
  let minY = Infinity, maxY = -Infinity;
  let hasPoints = false;
  functions.forEach(fn => {
    if (!fn.enabled) return;
    const samples = 200;
    for (let i = 0; i <= samples; i++) {
      const x = view.xMin + (i / samples) * (view.xMax - view.xMin);
      const y = evaluateExpression(fn.expr, x);
      if (isFinite(y)) {
        minY = Math.min(minY, y);
        maxY = Math.max(maxY, y);
        hasPoints = true;
      }
    }
  });
  if (hasPoints) {
    const padding = (maxY - minY) * 0.1 || 1;
    view.yMin = minY - padding;
    view.yMax = maxY + padding;
    updateViewInputs();
    draw();
  }
});

document.getElementById('resetView').addEventListener('click', () => {
  view.xMin = -10; view.xMax = 10; view.yMin = -10; view.yMax = 10;
  updateViewInputs();
  draw();
});

window.addEventListener('resize', resizeCanvas);

resizeCanvas();
updateFunctionInputs();
updateViewInputs();
canvas.style.cursor = 'grab';