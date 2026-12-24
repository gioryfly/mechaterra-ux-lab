import numpy as np
import pandas as pd
from sqlalchemy import select

from app.models import SusAnswer, Tester, TestSession


class Results:

    def __init__(self, sessions, sus):
        self.sessions = sessions
        self.sus = sus

    @classmethod
    def from_db(cls, db):
        sessions = []
        for session, tester in db.execute(
            select(TestSession, Tester).join(Tester).where(TestSession.finished)
        ):
            sessions.append({
                'session_id': session.id, 'tester_id': tester.id, 'task_id': session.task_id,
                'version': tester.version, 'group': tester.group, 'source': tester.source,
                'success': session.success, 'time_s': session.time_s,
                'errors': session.errors, 'gave_up': session.gave_up,
            })

        sus = []
        for answer, tester in db.execute(select(SusAnswer, Tester).join(Tester)):
            sus.append({
                'tester_id': tester.id, 'version': tester.version, 'group': tester.group,
                'source': tester.source, 'score': answer.score,
            })

        return cls(
            pd.DataFrame(sessions, columns=['session_id', 'tester_id', 'task_id', 'version', 'group',
                                            'source', 'success', 'time_s', 'errors', 'gave_up']),
            pd.DataFrame(sus, columns=['tester_id', 'version', 'group', 'source', 'score']),
        )

    def filter(self, **conditions):
        # пример: filter(version='A', group='школьник')
        sessions, sus = self.sessions, self.sus
        for column, value in conditions.items():
            sessions = sessions[sessions[column] == value]
            sus = sus[sus[column] == value]
        return Results(sessions, sus)

    def __len__(self):
        return len(self.sessions)

    def count_testers(self):
        return self.sessions['tester_id'].nunique()

    def success_interval(self):
        # бутстреп: 95% интервал разницы B - A
        by_tester = self.sessions.groupby(['version', 'tester_id'])['success'].mean()
        versions = by_tester.index.get_level_values('version')
        a = by_tester[versions == 'A'].to_numpy()
        b = by_tester[versions == 'B'].to_numpy()
        if len(a) < 5 or len(b) < 5:
            return None

        rng = np.random.default_rng(0)
        sample_a = rng.choice(a, size=(5000, len(a))).mean(axis=1)
        sample_b = rng.choice(b, size=(5000, len(b))).mean(axis=1)
        low, high = np.percentile((sample_b - sample_a) * 100, [2.5, 97.5])
        return round(low), round(high)
