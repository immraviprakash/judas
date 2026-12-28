# Data boundaries

The checkout is per user. data/ contains the SQLite notebook, task status, paths, IPC and diagnostic files. Windows DPAPI protects selected values such as the voice profile and preferences. Metadata and logs may remain readable. Exports can be plain text. Keep the entire folder private. The [Windows protection model](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) usually depends on the original Windows account and computer.

Microphone modes require explicit activation. Speech processing is local. A voice profile is an embedding and should be treated as biometric data. Any voice mode also accepts nearby people or recordings. The app PIN is a short experimental control. Use the Windows session lock for system protection. Do not dictate secrets.

Screen questions require a selected scope. One-time, task-limited and until-stopped grants differ. Full-display capture can include unrelated windows. Prefer a single synthetic window. Images are processed locally for requested questions. A page, screenshot or model answer is untrusted data. Stop observing revokes the grant. Confirm clicks and file changes separately.

Setup can contact package and model hosts. User-requested websites can contact their respective services. Installed apps have their own network policies. No remote microphone service is required.
