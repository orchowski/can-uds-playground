import json

NVM_PATH = "memory.json"


def load_nvm() -> dict:
    with open(NVM_PATH) as f:
        return json.load(f)


def save_nvm(nvm: dict) -> None:
    with open(NVM_PATH, "w") as f:
        json.dump(nvm, f)
