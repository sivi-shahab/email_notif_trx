import os
from pathlib import Path
import yaml
import json


if __name__ == "__main__":
    with open("config/application.yaml", 'r') as f:
        yaml_config = yaml.safe_load(f)
    print(json.dumps(yaml_config, indent=4))
