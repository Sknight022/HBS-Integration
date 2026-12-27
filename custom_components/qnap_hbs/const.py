from datetime import timedelta

DOMAIN = "qnap_hbs"
IDLE_INTERVAL = timedelta(minutes=5)
RUNNING_INTERVAL = timedelta(minutes=1)
PROBLEM_STATUSES = {"Failed", "Finished with warnings"}
