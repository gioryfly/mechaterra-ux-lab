// клики по макету, правильность проверяет сервер

const stage = document.getElementById('stage');
const picture = document.getElementById('screen');
const message = document.getElementById('message');
const steps = document.getElementById('steps').children;
const limit = Number(stage.dataset.limit) * 1000;

let sessionId = null;
let startTime = 0;
let errors = 0;
let finished = false;
let timerId = null;
let clicks = [];        // ещё не отправленные
let sending = false;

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

function getTime() {
    return Math.round(performance.now() - startTime);
}

// type: good, bad или пусто
function showMessage(text, type) {
    message.textContent = text;
    message.className = 'message ' + type;
}

function showStep(number) {
    for (let i = 0; i < steps.length; i++) {
        steps[i].className = i < number ? 'done' : '';
        if (i === number) {
            steps[i].className = 'current';
        }
        steps[i].textContent = i < number ? '✓' : i + 1;
    }
}

function showError() {
    finished = true;
    clearInterval(timerId);
    showMessage('Нет связи с сервером. Обнови страницу, чтобы начать задание заново.', 'bad');
}

function endTask(text, type) {
    finished = true;
    clearInterval(timerId);
    showMessage(text, type);
    setTimeout(() => location.reload(), 1500);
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
    document.getElementById('guide')?.remove();
    document.getElementById('tools').hidden = false;
    showMessage('Нажимай на макет так, как нажимал бы в игре.', '');
    showStep(0);
    startTime = performance.now();
    timerId = setInterval(updateTimer, 200);
}

function updateTimer() {
    const left = Math.max(0, limit - getTime());
    const timer = document.getElementById('timer');
    timer.textContent = Math.ceil(left / 1000) + ' с';
    timer.classList.toggle('hurry', left < 10000);
    if (left === 0) {
        finish(false);
    }
}

// место клика в координатах макета
function getPoint(event) {
    const box = picture.getBoundingClientRect();
    return {
        x: Math.round((event.clientX - box.left) / box.width * stage.dataset.width),
        y: Math.round((event.clientY - box.top) / box.height * stage.dataset.height),
    };
}

// проценты, чтобы метка не съезжала на телефоне
function addMark(className, box) {
    const mark = document.createElement('div');
    mark.className = className;
    mark.style.left = box.x / stage.dataset.width * 100 + '%';
    mark.style.top = box.y / stage.dataset.height * 100 + '%';
    if (box.w) {
        mark.style.width = box.w / stage.dataset.width * 100 + '%';
        mark.style.height = box.h / stage.dataset.height * 100 + '%';
    }
    stage.append(mark);
    return mark;
}

function showMiss(click) {
    const dot = addMark('dot', {x: click.x, y: click.y});
    setTimeout(() => dot.remove(), 900);
    picture.classList.remove('shake');
    void picture.offsetWidth;       // перезапуск анимации
    picture.classList.add('shake');
}

function onClick(event) {
    if (sessionId === null || finished) {
        return;
    }
    const point = getPoint(event);
    clicks.push({x: point.x, y: point.y, t_ms: getTime()});
    sendClicks();
}

// по одному, чтобы не сбился порядок
async function sendClicks() {
    if (sending) {
        return;
    }
    sending = true;
    try {
        while (clicks.length > 0 && !finished) {
            const click = clicks.shift();
            const result = await post('/api/sessions/' + sessionId + '/clicks', click);
            showResult(click, result);
        }
    } catch (error) {
        if (!finished) {
            showError();
        }
    }
    sending = false;
}

function showResult(click, result) {
    if (finished) {
        return;
    }
    if (result.is_correct) {
        document.querySelectorAll('.hint-area').forEach((area) => area.remove());
        addMark('done-area', result.box);
        showStep(result.step);
    }

    if (result.finished) {
        endTask(result.success ? 'Готово!' : 'Время вышло. Идём дальше.', result.success ? 'good' : 'bad');
    } else if (result.is_correct) {
        showMessage('Верно! Что дальше?', 'good');
    } else {
        errors += 1;
        showMiss(click);
        showMessage(result.is_early ? 'Это пригодится чуть позже. Сначала нужно другое.' : 'Не сюда, попробуй ещё.', 'bad');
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
        // задание уже завершено
    }
    endTask(gaveUp ? 'Ничего страшного, идём дальше.' : 'Время вышло. Идём дальше.', '');
}

async function showHint() {
    try {
        const hint = await post('/api/sessions/' + sessionId + '/hint', {});
        document.querySelectorAll('.hint-area').forEach((area) => area.remove());
        addMark('hint-area', hint.box);
        showMessage('Нажми сюда: ' + hint.title, '');
    } catch (error) {
        if (!finished) {
            showError();
        }
    }
}

document.getElementById('start').addEventListener('click', start);
picture.addEventListener('click', onClick);
document.getElementById('hint').addEventListener('click', showHint);
document.getElementById('give-up').addEventListener('click', () => finish(true));
