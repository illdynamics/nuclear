# Dependency inventory

This is a source inventory. No runtime libraries, keys, model weights, firmware or prebuilt binaries are bundled.

| Item | Scope | Licensing record |
|---|---|---|
| NUCLEAR and integrated Doctor source | In tree | Root MIT license retained |
| Supplied logos, concept and design PDFs | In tree | Supplied project material, no separate rights audit |
| Python 3.10+ standard library | Host | PSF and bundled component notices from host |
| GNU Make 4, GCC 14, GNU binutils | Build and analysis | Host GNU tools, no redistribution |
| Linux libc development files | Host agent and optional static lab | Host distribution terms apply to downstream binaries |
| OpenSSL CLI | Optional review | Host distribution |
| PyGObject, Gio, GLib and D-Bus utilities | Optional bus smoke | Host distribution |
| HTML browser | Optional static simulated UI | User-provided |

All component license fields govern the metadata only. Evaluate driver, firmware and recovery-image licenses independently before redistribution. The included CI workflow uses actions/checkout@v4. Local builds require no hosted actions.
