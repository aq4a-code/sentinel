import getpass
from adaption import Adaption

key = getpass.getpass("Adaption API key: ").strip()
client = Adaption(api_key=key)
client.datasets.download("327e1e06-c6f1-4654-84fa-5d4e3334da32").write_to_file("/workspaces/sentinel/dataset.csv")
print("saved")
