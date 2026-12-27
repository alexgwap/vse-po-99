import logging
import time


class UtcFormatter(logging.Formatter):
    converter = staticmethod(time.gmtime)
