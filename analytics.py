"""Explainable rules plus optional unsupervised cohort anomaly detection."""
from sklearn.ensemble import IsolationForest


def insights(rows):
    groups = {}
    for row in rows:
        if row['attendance'] is not None and row['score'] is not None and row['total'] >= 5 and row['exam_count'] >= 2:
            groups.setdefault((row['course'].casefold(), row['semester']), []).append(row)
    flagged, eligible = set(), set()
    for members in groups.values():
        if len(members) >= 10:
            x = [[m['attendance'], m['score']] for m in members]
            if len(set(map(tuple,x))) < 2:
                continue
            model = IsolationForest(n_estimators=100, contamination='auto', random_state=42, n_jobs=1)
            for m, prediction in zip(members, model.fit_predict(x)):
                eligible.add(m['id'])
                if prediction == -1:
                    flagged.add(m['id'])
    result = {}
    for row in rows:
        a, s = row['attendance'], row['score']
        messages = []
        if a is None:
            messages.append('Attendance data is not available yet.')
        elif a < 75:
            messages.append('Attendance below 75%; review missed classes and plan regular attendance.')
        if s is None:
            messages.append('Marks are not available yet.')
        elif s < 40:
            messages.append('Aggregate marks below 40%; revise fundamentals and seek academic support.')
        elif s < 60:
            messages.append('Practice weak topics and complete weekly revision tests.')
        elif s >= 85:
            messages.append('Strong aggregate performance; maintain consistency.')
        if not messages:
            messages.append('Maintain attendance and a regular study schedule.')
        anomaly = ('Unusual pattern — review context' if row['id'] in flagged else 'Within cohort pattern') if row['id'] in eligible else 'Not enough comparable data'
        result[row['id']] = dict(messages=messages, anomaly=anomaly,
                                 needs_support=(a is not None and a < 75) or (s is not None and s < 60))
    return result
