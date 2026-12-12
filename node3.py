import os
os.environ.setdefault("NODE_ID", "3")
os.environ.setdefault("ROLE", "node")
from node import main
main()
