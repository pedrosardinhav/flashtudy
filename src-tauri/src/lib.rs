use serde::{Deserialize, Serialize};
use std::{fs, path::PathBuf, process::{Child, Command, Stdio}, sync::Mutex};
use tauri::{Manager, WindowEvent};

const XP_PER_CORRECT: u32 = 15;
const XP_PER_REVIEW: u32 = 5;
const XP_PER_QUESTION_ADDED: u32 = 10;
const XP_PER_LEVEL: u32 = 100;

#[derive(Debug, Clone, Serialize, Deserialize)]
struct Question {
    id: u32,
    question: String,
    answer: String,
    mastered: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct Progress {
    xp: u32,
    level: u32,
    best_streak: u32,
    total_correct: u32,
    total_review: u32,
    questions_added: u32,
}

#[derive(Debug, Serialize)]
struct ProgressView {
    xp: u32,
    level: u32,
    best_streak: u32,
    total_correct: u32,
    total_review: u32,
    questions_added: u32,
    xp_needed: u32,
}

#[derive(Debug, Serialize)]
struct AppState {
    questions: Vec<Question>,
    progress: ProgressView,
}

fn data_dir() -> Result<PathBuf, String> {
    let dir = std::env::current_dir()
        .map_err(|error| error.to_string())?
        .join("data");
    fs::create_dir_all(&dir).map_err(|error| error.to_string())?;
    Ok(dir)
}

fn questions_file() -> Result<PathBuf, String> {
    Ok(data_dir()?.join("questions.json"))
}

fn progress_file() -> Result<PathBuf, String> {
    Ok(data_dir()?.join("progress.json"))
}

fn default_progress() -> Progress {
    Progress {
        xp: 0,
        level: 1,
        best_streak: 0,
        total_correct: 0,
        total_review: 0,
        questions_added: 0,
    }
}

fn load_questions_inner() -> Result<Vec<Question>, String> {
    let path = questions_file()?;
    if !path.exists() {
        fs::write(&path, "[]").map_err(|error| error.to_string())?;
    }
    let data = fs::read_to_string(path).map_err(|error| error.to_string())?;
    serde_json::from_str(&data).map_err(|error| error.to_string())
}

fn save_questions_inner(questions: &[Question]) -> Result<(), String> {
    let data = serde_json::to_string_pretty(questions).map_err(|error| error.to_string())?;
    fs::write(questions_file()?, data).map_err(|error| error.to_string())
}

fn load_progress_inner() -> Result<Progress, String> {
    let path = progress_file()?;
    if !path.exists() {
        let progress = default_progress();
        save_progress_inner(&progress)?;
        return Ok(progress);
    }
    let data = fs::read_to_string(path).map_err(|error| error.to_string())?;
    let progress: Progress = serde_json::from_str(&data).unwrap_or_else(|_| default_progress());
    Ok(progress)
}

struct BackendHandle(Mutex<Option<Child>>);

fn search_upward(start: PathBuf, levels: usize) -> Option<PathBuf> {
    let mut current = Some(start);
    for _ in 0..levels {
        if let Some(dir) = current.clone() {
            let candidate = dir.join("backend").join("flask_app.py");
            if candidate.exists() {
                return Some(candidate);
            }
            current = dir.parent().map(|p| p.to_path_buf());
        }
    }
    None
}

fn find_backend_script() -> Option<PathBuf> {
    if let Ok(cwd) = std::env::current_dir() {
        if let Some(found) = search_upward(cwd, 5) {
            return Some(found);
        }
    }
    if let Ok(exe_path) = std::env::current_exe() {
        if let Some(exe_dir) = exe_path.parent() {
            if let Some(found) = search_upward(exe_dir.to_path_buf(), 6) {
                return Some(found);
            }
        }
    }
    None
}

fn spawn_python_backend() -> Result<Child, String> {
    let python_cmd = if cfg!(target_os = "windows") { "python" } else { "python3" };
    let script_path = find_backend_script().ok_or_else(|| "Unable to locate backend/flask_app.py".to_string())?;

    Command::new(python_cmd)
        .arg(script_path)
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .map_err(|error| format!("Failed to spawn Python backend: {}", error))
}

fn save_progress_inner(progress: &Progress) -> Result<(), String> {
    let data = serde_json::to_string_pretty(progress).map_err(|error| error.to_string())?;
    fs::write(progress_file()?, data).map_err(|error| error.to_string())
}

fn award_xp(amount: u32, correct: u32, review: u32, questions_added: u32) -> Result<Progress, String> {
    let mut progress = load_progress_inner()?;
    progress.xp += amount;
    progress.total_correct += correct;
    progress.total_review += review;
    progress.questions_added += questions_added;

    while progress.xp >= progress.level * XP_PER_LEVEL {
        progress.xp -= progress.level * XP_PER_LEVEL;
        progress.level += 1;
    }

    save_progress_inner(&progress)?;
    Ok(progress)
}

fn progress_view(progress: Progress) -> ProgressView {
    ProgressView {
        xp_needed: progress.level * XP_PER_LEVEL,
        xp: progress.xp,
        level: progress.level,
        best_streak: progress.best_streak,
        total_correct: progress.total_correct,
        total_review: progress.total_review,
        questions_added: progress.questions_added,
    }
}

#[tauri::command]
fn load_state() -> Result<AppState, String> {
    Ok(AppState {
        questions: load_questions_inner()?,
        progress: progress_view(load_progress_inner()?),
    })
}

#[tauri::command]
fn add_question(question: String, answer: String) -> Result<AppState, String> {
    let mut questions = load_questions_inner()?;
    let id = questions.iter().map(|item| item.id).max().unwrap_or(0) + 1;
    questions.push(Question {
        id,
        question: question.trim().to_string(),
        answer: answer.trim().to_string(),
        mastered: false,
    });
    save_questions_inner(&questions)?;
    award_xp(XP_PER_QUESTION_ADDED, 0, 0, 1)?;
    load_state()
}

#[tauri::command]
fn update_question(question_id: u32, question: String, answer: String) -> Result<AppState, String> {
    let mut questions = load_questions_inner()?;
    if let Some(item) = questions.iter_mut().find(|item| item.id == question_id) {
        item.question = question.trim().to_string();
        item.answer = answer.trim().to_string();
    }
    save_questions_inner(&questions)?;
    load_state()
}

#[tauri::command]
fn delete_question(question_id: u32) -> Result<AppState, String> {
    let questions: Vec<Question> = load_questions_inner()?
        .into_iter()
        .filter(|item| item.id != question_id)
        .collect();
    save_questions_inner(&questions)?;
    load_state()
}

#[tauri::command]
fn record_correct_answer(question_id: u32, streak: u32) -> Result<AppState, String> {
    let mut questions = load_questions_inner()?;
    if let Some(item) = questions.iter_mut().find(|item| item.id == question_id) {
        item.mastered = true;
    }
    save_questions_inner(&questions)?;

    let mut progress = award_xp(XP_PER_CORRECT, 1, 0, 0)?;
    if streak > progress.best_streak {
        progress.best_streak = streak;
        save_progress_inner(&progress)?;
    }
    load_state()
}

#[tauri::command]
fn record_review_answer(question_id: u32) -> Result<AppState, String> {
    let mut questions = load_questions_inner()?;
    if let Some(item) = questions.iter_mut().find(|item| item.id == question_id) {
        item.mastered = false;
    }
    save_questions_inner(&questions)?;
    award_xp(XP_PER_REVIEW, 0, 1, 0)?;
    load_state()
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .setup(|app| {
            let backend_child = spawn_python_backend().ok();
            app.manage(BackendHandle(Mutex::new(backend_child)));
            Ok(())
        })
        .on_window_event(|window, event| {
            if let WindowEvent::CloseRequested { .. } = event {
                let app = window.app_handle();
                if let Some(mut handle) = app.state::<BackendHandle>().0.lock().unwrap().take() {
                    let _ = handle.kill();
                }
            }
        })
        .invoke_handler(tauri::generate_handler![
            load_state,
            add_question,
            update_question,
            delete_question,
            record_correct_answer,
            record_review_answer
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
