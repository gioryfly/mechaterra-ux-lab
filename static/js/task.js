// Отправляет клики по макету на сервер. Правильность клика проверяет Python.

const stage = document.getElementById('stage');
const message = document.getElementById('message');
const limit = Number(stage.dataset.limit) * 1000;

let sessionId = null;   // id прохождения, его выдаёт сервер
let startTime = 0;
let errors = 0;
let finished = false;
let timerId = null;
let clicks = [];        // клики, которые ещё не отправлены
let sending = false;

// Отправляет JSON на сервер и возвращает ответ
async function post(url, data) {
    const response = await fetch(url, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(data),
    });
    if (!response.ok) {
        throw new Error('Сервер ответил: ' + response.status);
    }
    return response.json();
}

// Сколько миллисекунд прошло с начала задания
function getTime() {
    return Math.round(performance.now() - startTime);
}

function showError() {
    finished = true;
    clearInterval(timerId);
    message.textContent = 'Нет связи с сервером. Обнови страницу, чтобы начать задание заново.';
}

function endTask(text) {
    finished = true;
    clearInterval(timerId);
    message.textContent = text;
    // Следующее задание выбирает сервер
    setTimeout(() => location.reload(), 1200);
}

async function start() {
    document.getElementById('start').disabled = true;
    try {
        const data = await post('/api/sessions', {
            tester_id: stage.dataset.tester,
            task_id: stage.dataset.task,
        });
        sessionId = data.id;
    } catch (error) {
        showError();
        return;
    }
    document.getElementById('cover').hidden = true;
    document.getElementById('tools').hidden = false;
    message.textContent = 'Нажимай на макет так, как нажимал бы в игре.';
    startTime = performance.now();
    timerId = setInterval(updateTimer, 200);
}

function updateTimer() {
    const left = Math.max(0, limit - getTime());
    document.getElementById('timer').textContent = Math.ceil(left / 1000) + ' с';
    if (left === 0) {
        finish(false);
    }
}

// Переводит место клика на странице в координаты макета
function getPoint(event) {
    const box = document.getElementById('screen').getBoundingClientRect();
    return {
        x: Math.round((event.clientX - box.left) / box.width * stage.dataset.width),
        y: Math.round((event.clientY - box.top) / box.height * stage.dataset.height),
        left: (event.clientX - box.left) / box.width * 100,
        top: (event.clientY - box.top) / box.height * 100,
    };
}

function showDot(point) {
    const dot = document.createElement('div');
    dot.className = 'dot';
    dot.style.left = point.left + '%';
    dot.style.top = point.top + '%';
    stage.append(dot);
    setTimeout(() => dot.remove(), 500);
}

function onClick(event) {
    if (sessionId === null || finished) {
        return;
    }
    const point = getPoint(event);
    showDot(point);
    clicks.push({x: point.x, y: point.y, t_ms: getTime()});
    sendClicks();
}

// Отправляет клики по одному, чтобы сервер получил их в правильном порядке
async function sendClicks() {
    if (sending) {
        return;
    }
    sending = true;
    try {
        while (clicks.length > 0 && !finished) {
            const click = clicks.shift();
            showResult(await post('/api/sessions/' + sessionId + '/clicks', click));
        }
    } catch (error) {
        if (!finished) {
            showError();
        }
    }
    sending = false;
}

function showResult(result) {
    if (finished) {
        return;
    }
    if (result.finished) {
        endTask(result.success ? 'Готово!' : 'Время вышло. Идём дальше.');
    } else if (result.is_correct) {
        message.textContent = 'Верно, теперь следующий шаг.';
        document.getElementById('step').textContent =
            'Шаг ' + (result.step + 1) + ' из ' + stage.dataset.steps;
    } else {
        errors += 1;
        message.textContent = 'Не сюда, попробуй ещё.';
        if (errors >= 3) {
            document.getElementById('hint').hidden = false;
        }
    }
}

async function finish(gaveUp) {
    if (finished) {
        return;
    }
    finished = true;
    clearInterval(timerId);
    try {
        await post('/api/sessions/' + sessionId + '/finish', {t_ms: getTime(), gave_up: gaveUp});
    } catch (error) {
        // Последний клик мог завершить задание раньше: страница обновится и покажет следующее
    }
    endTask(gaveUp ? 'Ничего страшного, идём дальше.' : 'Время вышло. Идём дальше.');
}

async function showHint() {
    try {
        const data = await post('/api/sessions/' + sessionId + '/hint', {});
        message.textContent = data.hint;
    } catch (error) {
        showError();
    }
}

document.getElementById('start').addEventListener('click', start);
document.getElementById('screen').addEventListener('click', onClick);
document.getElementById('hint').addEventListener('click', showHint);
document.getElementById('give-up').addEventListener('click', () => finish(true));
