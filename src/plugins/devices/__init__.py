from importlib import import_module
from pkgutil import walk_packages

# Importing a profile registers it in SerialDevice.__subclasses__().
for info in walk_packages(__path__, __name__ + '.'):
    import_module(info.name)
