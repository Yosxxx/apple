"""The phone of the landing page: the newest phone of the history, in every finish of colours/iphone.colours.json."""
import importlib
import history

def build(model):
    importlib.reload(history).build("2026")                 # read again, so that its own copy of WEB is the right one
