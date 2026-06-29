"""
A sample Flask-like web app with intentional issues for the agent to find.
This is the TARGET code — not the agent itself.
"""

import os
import json

# Hardcoded secret — security issue!
DATABASE_PASSWORD = "supersecret123"
API_KEY = "sk-abc123hardcoded"

def get_user(user_id):
    # TODO: add input validation
    users = {1: "Alice", 2: "Bob", 3: "Charlie"}
    return users[user_id]   # KeyError if user_id not in dict


def calculate_average(numbers):
    # Bug: division by zero when list is empty
    total = sum(numbers)
    return total / len(numbers)


def read_config(path):
    try:
        with open(path) as f:
            return json.load(f)
    except:   # bare except — swallows all errors including KeyboardInterrupt
        return {}


def process_data(items):
    result = []
    for i in range(len(items)):   # should use enumerate or direct iteration
        print(f"Processing item {i}: {items[i]}")   # debug print left in
        result.append(items[i] * 2)
    return result


class UserManager:
    def __init__(self):
        self.users = []

    def add_user(self, name, password):
        # Storing plain-text password — security issue
        self.users.append({"name": name, "password": password})

    def find_user(self, name):
        for user in self.users:
            if user["name"] == name:
                return user
        # Returns None implicitly — callers might not check


def main():
    # FIXME: this crashes on empty list
    avg = calculate_average([])
    print(f"Average: {avg}")

    mgr = UserManager()
    mgr.add_user("alice", "password123")

    config = read_config("config.json")
    print(config)


if __name__ == "__main__":
    main()
