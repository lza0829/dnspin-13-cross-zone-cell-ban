import os
import tempfile

# 单测各自独立库，避免碰到开发库；需在 app.db 导入前生效。
os.environ.setdefault("数据目录", tempfile.mkdtemp(prefix="dnspin-test-"))
