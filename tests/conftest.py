"""Never execute the test suite against a user's live accounting database."""
import os
import tempfile
import atexit

_sandbox = tempfile.TemporaryDirectory(prefix='halo-test-')
os.environ['HALO_DATA_DIR'] = _sandbox.name
atexit.register(_sandbox.cleanup)
