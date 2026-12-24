"""Проверка без сайта: загружает данные в базу и печатает сравнение версий."""
from app.models import Session
from app.services.loader import create_database
from app.services.metrics import ALL_METRICS
from app.services.results import Results


def main():
    create_database()
    with Session() as db:
        results = Results.from_db(db)

    kids = results.filter(group='школьник')
    print(f'Прохождений: {len(results)}, из них школьники: {len(kids)}')
    for metric in ALL_METRICS:
        row = metric.compare(kids)
        print(f"{row['title']}: A {row['a']}, B {row['b']}, лучше {row['winner']}")

    low, high = kids.success_interval()
    print(f'Прирост успеха B - A: от {low} до {high} п.п.')


if __name__ == '__main__':
    main()
