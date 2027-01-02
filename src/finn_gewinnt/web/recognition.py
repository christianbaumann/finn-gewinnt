"""Wertet Shots in einem eigenen Thread der Reihe nach aus.

Die Warteschlange teilt das Lock der `LiveSession`: gerechnet wird ohne, übernommen mit Lock.
"""

import threading
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


@dataclass(eq=False)
class Job:
    apply: Callable[[Any], None]  # mit Lock, bekommt das Ergebnis von `compute`
    compute: Callable[[], Any] = lambda: None  # ohne Lock
    abandon: Callable[[], None] = lambda: None  # mit Lock, wenn `compute` fehlschlägt
    done: threading.Event = field(default_factory=threading.Event)  # erledigt oder verworfen


class RecognitionQueue:
    def __init__(self, lock: threading.Lock, report: Callable[[Exception], None]):
        self._changed = threading.Condition(lock)
        self._report = report
        # Der laufende Auftrag bleibt vorn, bis er übernommen ist
        self._jobs: deque[Job] = deque()
        self._stopped = False
        self._thread = threading.Thread(target=self._run, daemon=True)

    @property
    def pending(self) -> bool:
        return bool(self._jobs)

    def put(self, job: Job) -> None:
        """Mit gehaltenem Lock."""
        self._jobs.append(job)
        self._changed.notify()

    def discard(self) -> None:
        """Mit gehaltenem Lock: wartende Aufträge und ein laufendes Ergebnis fallen weg."""
        for job in self._jobs:
            job.done.set()
        self._jobs.clear()

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        with self._changed:
            self._stopped = True
            self.discard()
            self._changed.notify()
        if self._thread.is_alive():
            self._thread.join()

    def run_pending(self) -> None:
        """Ohne Thread: alles Wartende im Aufrufer erledigen."""
        while self._jobs:
            self._work(self._jobs[0])

    def _run(self) -> None:
        while True:
            with self._changed:
                self._changed.wait_for(lambda: self._jobs or self._stopped)
                if self._stopped:
                    return
                job = self._jobs[0]
            self._work(job)

    def _work(self, job: Job) -> None:
        result = failure = None
        try:
            result = job.compute()
        except Exception as error:
            failure = error
        with self._changed:
            if not self._jobs or self._jobs[0] is not job:
                return
            try:
                if failure:
                    job.abandon()
                    self._report(failure)
                else:
                    job.apply(result)
            except Exception as error:
                self._report(error)
            finally:
                self._jobs.popleft()
                job.done.set()
