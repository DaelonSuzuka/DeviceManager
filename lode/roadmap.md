# Roadmap

- **Revive production-line testing.** The LDG production line used Servitor for a few years and quietly stopped — most likely an app error nobody reported. Rather than chase it now, the plan is to wait for the next product generation (expected to have programmatic test routines built into firmware), then fix up the app, set up a fresh mini-PC bench machine, and put it back into production service.

- **Extract the plugin loader into a standalone package.** Develop it in Stagehand, which has the real requirements (user-provided plugins, zipped packages, metadata), then port the clean version back here. See [architecture/plugin-system.md](architecture/plugin-system.md).
