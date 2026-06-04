use std::io::{BufRead, BufReader};
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use tauri::menu::{MenuBuilder, MenuItemBuilder};
use tauri::tray::TrayIconBuilder;
use tauri::{Emitter, Manager};

/// Find the backend directory by walking up from the current executable or cwd.
fn find_backend_dir() -> PathBuf {
    // Try relative to the manifest dir (works in dev mode via cargo)
    if let Ok(manifest_dir) = std::env::var("CARGO_MANIFEST_DIR") {
        let candidate = PathBuf::from(&manifest_dir).join("../backend");
        if candidate.join("app/main.py").exists() {
            return candidate.canonicalize().unwrap_or(candidate);
        }
    }
    // Try relative to cwd (project root when running tauri dev)
    if let Ok(cwd) = std::env::current_dir() {
        let candidate = cwd.join("backend");
        if candidate.join("app/main.py").exists() {
            return candidate;
        }
    }
    // Fallback
    PathBuf::from("../backend")
}

/// Resolve the Python executable to use.
/// Priority: BOOKTTS_PYTHON env var > conda base > system python
fn find_python() -> String {
    if let Ok(py) = std::env::var("BOOKTTS_PYTHON") {
        return py;
    }
    // Common conda base location on Windows
    let conda_py = PathBuf::from(r"D:\ProgramData\miniconda3\python.exe");
    if conda_py.exists() {
        return conda_py.to_string_lossy().to_string();
    }
    "python".to_string()
}

/// Spawn a thread that reads the child's stderr and logs each line.
fn pipe_stderr(child: &mut Child) {
    if let Some(stderr) = child.stderr.take() {
        std::thread::spawn(move || {
            let reader = BufReader::new(stderr);
            for line in reader.lines() {
                match line {
                    Ok(l) => {
                        if !l.trim().is_empty() {
                            log::error!("[backend] {}", l);
                        }
                    }
                    Err(_) => break,
                }
            }
        });
    }
}

/// Poll the backend health endpoint until it responds or timeout.
fn wait_for_backend_ready(port: u16, max_retries: u32) -> bool {
    let url = format!("http://127.0.0.1:{}/health", port);
    for i in 0..max_retries {
        if let Ok(resp) = reqwest::blocking::get(&url) {
            if resp.status().is_success() {
                log::info!("Backend is ready after {} attempts", i + 1);
                return true;
            }
        }
        std::thread::sleep(std::time::Duration::from_millis(500));
    }
    log::warn!("Backend did not become ready after {} attempts", max_retries);
    false
}

/// Holds the FastAPI backend child process handle.
pub struct BackendProcess(Mutex<Option<Child>>);

/// Tauri command: start the FastAPI backend if not already running.
/// Returns the port number on success.
#[tauri::command]
fn start_backend(state: tauri::State<BackendProcess>) -> Result<u16, String> {
    let mut child_guard = state.0.lock().map_err(|e| e.to_string())?;
    if child_guard.is_some() {
        log::info!("Backend is already running");
        return Ok(8000);
    }

    let backend_dir = find_backend_dir();
    let python = find_python();
    log::info!("Backend directory: {:?}", backend_dir);
    log::info!("Python executable: {}", python);
    let child = Command::new(&python)
        .args(["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"])
        .current_dir(&backend_dir)
        .env("PYTHONPATH", &backend_dir)
        .env("PYTHONIOENCODING", "utf-8")
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| format!("Failed to start backend: {}", e))?;

    let mut child = child;
    pipe_stderr(&mut child);
    *child_guard = Some(child);
    log::info!("Backend process spawned, waiting for ready...");
    wait_for_backend_ready(8000, 30);
    Ok(8000)
}

/// Tauri command: stop the FastAPI backend if running.
#[tauri::command]
fn stop_backend(state: tauri::State<BackendProcess>) -> Result<(), String> {
    let mut child_guard = state.0.lock().map_err(|e| e.to_string())?;
    if let Some(mut child) = child_guard.take() {
        child.kill().map_err(|e| e.to_string())?;
        log::info!("Backend stopped");
    }
    Ok(())
}

/// Extracts .txt file paths from command line arguments (used on Windows
/// when a file is opened via file association).
fn extract_file_args() -> Vec<String> {
    std::env::args()
        .skip(1) // skip the executable path
        .filter(|arg| {
            !arg.starts_with('-') && arg.to_lowercase().ends_with(".txt")
        })
        .collect()
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let app = tauri::Builder::default()
        .plugin(
            tauri_plugin_log::Builder::default()
                .level(log::LevelFilter::Info)
                .build(),
        )
        .plugin(tauri_plugin_notification::init())
        .manage(BackendProcess(Mutex::new(None)))
        .invoke_handler(tauri::generate_handler![start_backend, stop_backend])
        .setup(|app| {
            // Start the FastAPI backend on app launch
            let state = app.state::<BackendProcess>();
            let mut guard = state.0.lock().unwrap();
            let backend_dir = find_backend_dir();
            let python = find_python();
            log::info!("Backend directory: {:?}", backend_dir);
            log::info!("Python executable: {}", python);
            match Command::new(&python)
                .args(["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"])
                .current_dir(&backend_dir)
                .env("PYTHONPATH", &backend_dir)
                .env("PYTHONIOENCODING", "utf-8")
                .stdout(Stdio::piped())
                .stderr(Stdio::piped())
                .spawn()
            {
                Ok(mut child) => {
                    pipe_stderr(&mut child);
                    *guard = Some(child);
                    log::info!("Backend process spawned, waiting for ready...");
                    wait_for_backend_ready(8000, 30);
                }
                Err(e) => {
                    log::error!("Failed to start backend: {}", e);
                }
            }
            drop(guard);

            // Create tray menu
            let show_item = MenuItemBuilder::with_id("show", "显示窗口").build(app)?;
            let quit_item = MenuItemBuilder::with_id("quit", "退出").build(app)?;
            let menu = MenuBuilder::new(app)
                .items(&[&show_item, &quit_item])
                .build()?;

            // Create tray icon with menu
            let _tray = TrayIconBuilder::new()
                .menu(&menu)
                .on_menu_event(move |app, event| {
                    match event.id().as_ref() {
                        "show" => {
                            if let Some(window) = app.get_webview_window("main") {
                                let _ = window.show();
                                let _ = window.set_focus();
                            }
                        }
                        "quit" => {
                            let state = app.state::<BackendProcess>();
                            let mut guard = state.0.lock().unwrap();
                            if let Some(mut child) = guard.take() {
                                let _ = child.kill();
                                log::info!("Backend stopped");
                            }
                            app.exit(0);
                        }
                        _ => {}
                    }
                })
                .build(app)?;

            // Intercept close button — hide to tray instead of quitting
            if let Some(window) = app.get_webview_window("main") {
                let window_clone = window.clone();
                window.on_window_event(move |event| {
                    if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                        api.prevent_close();
                        let _ = window_clone.hide();
                    }
                });
            }

            // Check if a .txt file was passed via command line (Windows file association)
            let file_args = extract_file_args();
            if !file_args.is_empty() {
                log::info!("File association args detected: {:?}", file_args);
                // Delay emit slightly to ensure the frontend has loaded
                if let Some(window) = app.get_webview_window("main") {
                    let window_clone = window.clone();
                    std::thread::spawn(move || {
                        std::thread::sleep(std::time::Duration::from_millis(1500));
                        let _ = window_clone.emit("file-opened", &file_args);
                        log::info!("Delayed file-opened event emitted");
                    });
                }
            }

            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building tauri application");

    // Run the event loop and handle file-opened events (macOS/iOS/Android)
    app.run(|_app_handle, _event| {
        #[cfg(any(target_os = "macos", target_os = "ios", target_os = "android"))]
        if let tauri::RunEvent::Opened { urls } = _event {
            let paths: Vec<String> = urls
                .iter()
                .filter_map(|u| u.to_file_path().ok())
                .filter(|p| {
                    p.extension()
                        .map(|e| e.to_string_lossy().to_lowercase() == "txt")
                        .unwrap_or(false)
                })
                .map(|p| p.to_string_lossy().to_string())
                .collect();
            if !paths.is_empty() {
                if let Some(window) = _app_handle.get_webview_window("main") {
                    let _ = window.show();
                    let _ = window.set_focus();
                    let _ = window.emit("file-opened", &paths);
                    log::info!("Opened event: emitted file-opened with {} file(s)", paths.len());
                }
            }
        }
    });
}
