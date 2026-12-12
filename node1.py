# -*- coding: utf-8 -*-
"""شروع Node شماره ۱ — فقط برای راحتی اجرا."""
import os
os.environ.setdefault("NODE_ID", "1")
from node import main
import asyncio
asyncio.run(main())
