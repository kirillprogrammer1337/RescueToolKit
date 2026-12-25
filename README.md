🛡️ Rescue ToolKit 2027 — All-in-One Windows Incident Response, Malware Removal & System Recovery Suite

Rescue ToolKit 2027 is a lightweight (~12 MB), fully portable, open-source utility written in Python for emergency Windows 10 and Windows 11 system recovery and malware remediation. It consolidates the capabilities of multiple classic system administration and forensic tools into a single unified interface: an advanced process manager, autorun and WMI inspector, anti-RAT hardware monitor, system policy unlocker, and a kernel-level interactive console.
The core philosophy behind the project is maximum autonomy, transparency, and extensibility. The toolkit requires no installation, takes up only ~12 MB, runs reliably on both live infected machines and offline WinPE / LiveCD environments, and features a built-in Python modding engine that allows anyone to extend its functionality with custom scripts.

🔥 Why Rescue ToolKit 2027 Was Built

Modern malware—ranging from stealthy crypto-miners and info-stealers to Remote Access Trojans (RATs) and screen lockers—rarely relies on a simple Startup folder shortcut. Instead, threats hijack system shells (Shell and Userinit), disable Task Manager and Registry Editor, persist inside hidden WMI event subscriptions, inject malicious libraries via DLL Hijacking, and silently access webcams or microphones.
Normally, cleaning up an infected system requires carrying a dozen separate utilities on a USB drive. Rescue ToolKit 2027 solves this by bringing every essential diagnostic, forensic, and recovery module together in one compact window.

⚙️ Architecture & Modules Breakdown (15+ Tabs)


1. Dual Execution Modes & NT AUTHORITY\SYSTEM Console

The utility dynamically adapts to its current privilege level:
• USER Mode: Safely inspects user-level environments without crashing on Access Denied errors, offering a 1-click UAC button to elevate privileges on demand.
• ADMIN / SYSTEM Mode: Unlocks full OS control. The built-in interactive terminal at the bottom of the window allows seamless switching between standard CMD, PowerShell, and spawning shells directly as NT AUTHORITY\SYSTEM—the highest privilege level in Windows.

2. Offline Recovery & WinPE / LiveCD Support

When Windows refuses to boot due to malware tampering or corrupted system files, Rescue ToolKit 2027 can be launched from a bootable WinPE USB drive. You can point it to an external Windows directory and mount an offline NTUSER.DAT registry hive to clean persistence keys and repair the OS before it even boots.

3. Process Inspector & Anti-Hijack Protection

• Parent PID Lineage: Tracks full parent-child process relationships to immediately spot anomalies (such as a system binary spawned by a browser or temporary script instead of services.exe).
• DLL Hijacking & Path Spoofing Detector: Identifies attempts to hijack system executables or sideload malicious DLLs while properly whitelisting legitimate Windows system directories.
• Instant SHA-256 Lookup: Computes the cryptographic hash of any suspicious binary and opens its report on VirusTotal in one click.

4. Anti-RAT Monitor (Webcam & Microphone)

A dedicated real-time monitor tracks which applications are actively accessing your webcam or microphone. Any unsigned or non-Microsoft executable attempting to use audio/video hardware is immediately flagged, allowing you to terminate unauthorized surveillance on the spot.

5. Deep Autorun, Services & WMI Scanner

Beyond standard Run / RunOnce registry keys, Scheduled Tasks, and Windows Services, the toolkit inspects the hidden WMI Event Subscription database (root\subscription), where fileless miners and backdoors often hide invisible to the standard Task Manager.

6. System Policy & Restriction Unlocker

A built-in policy restorer removes common malware-imposed restrictions in one click—re-enabling Task Manager (DisableTaskMgr), Registry Editor (DisableRegistryTools), Command Prompt (DisableCMD), Control Panel, and Explorer options, alongside a built-in hosts file viewer and reset tool.

7. Live & WinRE System Repair

A dedicated recovery tab provides instant fixes for critical Windows components:
• Restoring hijacked LogonUI.exe and Winlogon registry entries.
• Diagnosing WinRE volumes and rebuilding bootloaders via bcdboot.
• Toggling SafeBoot configuration flags.
• Stripping hidden and system attributes (-h -s) from user files.
• Automatic backup creation prior to modifications and 1-click quarantine restoration.

8. Forensics, Network & Triage Tools

• Recent Files (48h): Quickly locates executables and scripts created or modified within the last 48 hours.
• Network & Ports: Live TCP/UDP connection monitor mapped directly to owning PIDs and process names.
• Built-in HEX Viewer: Inspects binary headers and file contents without needing external editors.
• Hardware Telemetry: Real-time CPU/RAM load bars and temperature sensors to detect hidden mining activity.
• ZIP Triage & JSON Export: Packages a complete snapshot of system diagnostics into a single archive for offline analysis.
• Always on Top Mode: Keeps the toolkit window above aggressive full-screen ransom/locker overlays.

🧩 Modding Engine (mods/): Extensible Like a Game Engine

One of the standout features of Rescue ToolKit 2027 is its open plugin architecture. Designed like a game engine for modders, it allows researchers, sysadmins, and viewers to write custom remediation modules without recompiling the executable:
1. On first launch, the utility automatically creates a mods/ directory.
2. Any developer can drop a .py script containing custom fixes, signatures, or automation routines into that folder.
3. Clicking "Load Mods" in the top-right corner dynamically loads and executes the plugin inside the toolkit environment.

🌍 Internationalization & Design

Built for both English-speaking and Russian-speaking communities:
• Instant EN / RU interface language toggle at runtime.
• Built-in Dark Mode and Light Mode themes.
• Released under the permissive MIT License, encouraging anyone to audit the source code, build custom mods, and contribute improvements.
