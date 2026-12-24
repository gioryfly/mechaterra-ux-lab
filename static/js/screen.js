// Отмечает новый элемент на макете двумя кликами по углам.

const stage = document.getElementById('stage');
const picture = document.getElementById('screen');
const form = document.getElementById('element-form');
const area = document.getElementById('new-area');
const help = document.getElementById('help');

let corner = null;      // первый угол, пока не выбран второй

function getPoint(event) {
    const box = picture.getBoundingClientRect();
    return {
        x: Math.round((event.clientX - box.left) / box.width * stage.dataset.width),
        y: Math.round((event.clientY - box.top) / box.height * stage.dataset.height),
    };
}

function showArea(a, b) {
    area.style.left = Math.min(a.x, b.x) / stage.dataset.width * 100 + '%';
    area.style.top = Math.min(a.y, b.y) / stage.dataset.height * 100 + '%';
    area.style.width = Math.abs(a.x - b.x) / stage.dataset.width * 100 + '%';
    area.style.height = Math.abs(a.y - b.y) / stage.dataset.height * 100 + '%';
    area.hidden = false;
}

picture.addEventListener('click', (event) => {
    const point = getPoint(event);
    if (corner === null) {
        corner = point;
        showArea(point, point);
        document.getElementById('save-element').disabled = true;
        help.textContent = 'Теперь нажми противоположный угол.';
        return;
    }
    showArea(corner, point);
    form.elements.x1.value = corner.x;
    form.elements.y1.value = corner.y;
    form.elements.x2.value = point.x;
    form.elements.y2.value = point.y;
    document.getElementById('save-element').disabled = false;
    help.textContent = 'Элемент отмечен. Напиши его название ниже или отметь заново.';
    corner = null;
});
