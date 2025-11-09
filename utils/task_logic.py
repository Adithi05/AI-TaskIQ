# utils/task_logic.py
def estimate_task_size(description, required_skills):
    """
    Simple rule-based task size estimator.
    Larger descriptions or many skills => larger task.
    """

    words = len(description.split())
    num_skills = len(required_skills.split(','))

    # basic scoring
    score = (words / 20) + (num_skills * 2)

    if score < 5:
        return "small"
    elif score < 10:
        return "medium"
    else:
        return "large"


def assign_team(task, employees):
    """
    Select employees automatically based on skills & workload.
    """
    team = []
    required_skills = [s.strip().lower() for s in task['required_skills'].split(',')]
    team_size = 1 if task['size'] == 'small' else 2 if task['size'] == 'medium' else 3

    # Sort employees by workload (ascending)
    sorted_emps = sorted(employees, key=lambda e: e['workload'])

    for emp in sorted_emps:
        emp_skills = [s.strip().lower() for s in emp['skills'].split(',')]
        # check skill overlap
        if any(skill in emp_skills for skill in required_skills):
            team.append(emp)
        if len(team) >= team_size:
            break

    return team
