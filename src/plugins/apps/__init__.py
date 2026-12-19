from importlib import import_module
from pkgutil import walk_packages

from qtstrap import QWidget


def _discover_apps():
    for info in walk_packages(__path__, __name__ + '.'):
        module = import_module(info.name)
        for name, cls in vars(module).items():
            if (
                name.endswith('App')
                and isinstance(cls, type)
                and issubclass(cls, QWidget)
                and cls.__module__ == module.__name__
                and cls.__name__ == name
            ):
                yield cls


# Keep Servitor first, then standalone tabs before nested packages as before.
apps = sorted(_discover_apps(), key=lambda cls: (cls.__name__ != 'ServitorApp', cls.__module__.count('.')))
