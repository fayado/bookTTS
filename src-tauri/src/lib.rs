use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use tauri::menu::{MenuBuilder, MenuItemBuilder};
use tauri::tray::TrayIconBuilder;
use tauri::Manager;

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

    let child = Command::new("python")
        .args(["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"])
        .current_dir("../backend")
        .env("PYTHONPATH", ".")
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| format!("Failed to start backend: {}", e))?;

    *child_guard = Some(child);
    log::info!("Backend started on port 8000");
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

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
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
            match Command::new("python")
                .args(["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"])
                .current_dir("../backend")
                .env("PYTHONPATH", ".")
                .stdout(Stdio::piped())
                .stderr(Stdio::piped())
                .spawn()
            {
                Ok(child) => {
                    *guard = Some(child);
                    log::info!("Backend started on port 8000");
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

            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
