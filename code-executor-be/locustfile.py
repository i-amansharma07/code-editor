# locustfile.py
from locust import HttpUser, task, between

class CodeRunnerUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def run_code(self):
        self.client.post("/execute", json={
            "language": "python",
            "code": "print(sum(range(1000000)))"
        }, timeout=10)