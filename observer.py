from abc import ABC, abstractmethod


class Observer(ABC):
    # Метод, который вызывается при обновлении данных
    @abstractmethod
    def update(self, data: dict) -> None:
        pass


class Observable:
    def __init__(self):
        self._observers: list[Observer] = []

    # Подписываем наблюдателя
    def add_observer(self, observer: Observer) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    # Отписываем наблюдателя
    def remove_observer(self, observer: Observer) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    # Рассылаем новые данные всем подписчикам
    def notify_observers(self, data: dict) -> None:
        for observer in self._observers:
            observer.update(data)