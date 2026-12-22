mod sha256;

use std::env;
use std::fs::{self, OpenOptions};
use std::io::{self, BufRead, Write};
use std::path::{Path, PathBuf};
use std::process::Command;

include!(concat!(env!("OUT_DIR"), "/embedded_data.rs"));

const BACKUP_DIR_NAME: &str = "_portal2_arabic_backup";
const STATE_FILE_NAME: &str = "added_files.txt";
const LOG_FILE_NAME: &str = "portal2_arabic_installer.log";

fn log_line(msg: &str) {
    println!("{}", msg);
    if let Ok(mut exe_dir) = env::current_exe() {
        exe_dir.pop();
        if let Ok(mut f) = OpenOptions::new().create(true).append(true).open(exe_dir.join(LOG_FILE_NAME)) {
            let _ = writeln!(f, "{}", msg);
        }
    }
}

fn sha256_file(path: &Path) -> io::Result<String> {
    let bytes = fs::read(path)?;
    Ok(sha256::sha256_hex(&bytes))
}

fn is_portal2_running() -> bool {
    let out = Command::new("tasklist")
        .args(["/FI", "IMAGENAME eq portal2.exe", "/NH"])
        .output();
    match out {
        Ok(o) => String::from_utf8_lossy(&o.stdout).to_lowercase().contains("portal2.exe"),
        Err(_) => false,
    }
}

fn discover_steam_libraries() -> Vec<PathBuf> {
    let mut libs = Vec::new();
    let base_candidates = [
        r"C:\Program Files (x86)\Steam",
        r"C:\Program Files\Steam",
        r"C:\SteamLibrary",
        r"D:\SteamLibrary",
        r"E:\SteamLibrary",
        r"F:\SteamLibrary",
        r"G:\SteamLibrary",
    ];
    for c in base_candidates {
        let p = PathBuf::from(c);
        if p.exists() {
            libs.push(p.clone());
            let vdf = p.join("steamapps").join("libraryfolders.vdf");
            if let Ok(txt) = fs::read_to_string(&vdf) {
                for line in txt.lines() {
                    let t = line.trim();
                    if t.starts_with("\"path\"") {
                        let rest = &t[6..];
                        if let Some(q1) = rest.find('"') {
                            let r2 = &rest[q1 + 1..];
                            if let Some(q2) = r2.find('"') {
                                let lib = PathBuf::from(r2[..q2].replace("\\\\", "\\"));
                                if lib.exists() && !libs.contains(&lib) {
                                    libs.push(lib);
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    libs
}

fn find_portal2_dir() -> Option<PathBuf> {
    for lib in discover_steam_libraries() {
        let p1 = lib.join("steamapps").join("common").join("Portal 2");
        if p1.join("portal2.exe").exists() {
            return Some(p1);
        }
        let p2 = lib.join("common").join("Portal 2");
        if p2.join("portal2.exe").exists() {
            return Some(p2);
        }
    }
    None
}

fn prompt_line(prompt: &str) -> String {
    print!("{}", prompt);
    let _ = io::stdout().flush();
    let mut buf = String::new();
    let _ = io::stdin().lock().read_line(&mut buf);
    buf.trim().trim_matches('"').to_string()
}

fn resolve_game_dir(cli_dir: Option<String>) -> Result<PathBuf, String> {
    let dir = match cli_dir {
        Some(d) => PathBuf::from(d.trim().trim_matches('"')),
        None => match find_portal2_dir() {
            Some(found) => {
                log_line(&format!("[OK] Found Portal 2 at: {}", found.display()));
                found
            }
            None => {
                let entered = prompt_line("Enter Portal 2 folder path (containing portal2.exe): ");
                PathBuf::from(entered)
            }
        },
    };
    if !dir.join("portal2.exe").exists() {
        return Err(format!("portal2.exe not found in '{}'", dir.display()));
    }
    Ok(dir)
}

fn check_supported_build(game_dir: &Path) -> Result<(), String> {
    let steam_inf = game_dir.join("portal2").join("steam.inf");
    if steam_inf.exists() {
        let txt = fs::read_to_string(&steam_inf).map_err(|e| format!("Failed reading steam.inf: {}", e))?;
        if !txt.contains("appID=620") {
            return Err("Unsupported build: appID=620 not found in portal2\\steam.inf".to_string());
        }
    }
    Ok(())
}

fn cmd_install(game_dir: &Path, skip_process_check: bool) -> Result<(), String> {
    if !skip_process_check && is_portal2_running() {
        return Err("Please close Portal 2 before installing/updating the Arabic patch.".to_string());
    }
    check_supported_build(game_dir)?;

    let backup_dir = game_dir.join(BACKUP_DIR_NAME);
    if !backup_dir.exists() {
        // Verify original file hashes before first-time install
        let mut mismatches = 0usize;
        for (rel, expected_sha) in ORIGINAL_HASHES {
            let fp = game_dir.join(rel);
            if fp.exists() {
                let actual = sha256_file(&fp).map_err(|e| format!("Hash failed for {}: {}", rel, e))?;
                if &actual != expected_sha {
                    log_line(&format!("[WARN] Hash mismatch on '{}' (expected {}, got {})", rel, expected_sha, actual));
                    mismatches += 1;
                }
            }
        }
        if mismatches > 0 {
            return Err(format!(
                "Unsupported or already-modified Portal 2 files detected ({} mismatches). Verify game integrity in Steam and retry.",
                mismatches
            ));
        }

        fs::create_dir_all(&backup_dir).map_err(|e| format!("Cannot create backup dir: {}", e))?;
        let mut added_files = Vec::new();
        for (rel, _, _) in PAYLOAD_FILES {
            let dst = game_dir.join(rel);
            if dst.exists() {
                let bkp = backup_dir.join(rel);
                if let Some(parent) = bkp.parent() {
                    fs::create_dir_all(parent).map_err(|e| format!("Cannot create backup subdir: {}", e))?;
                }
                fs::copy(&dst, &bkp).map_err(|e| format!("Backup copy failed for {}: {}", rel, e))?;
            } else {
                added_files.push(*rel);
            }
        }
        fs::write(backup_dir.join(STATE_FILE_NAME), added_files.join("\n"))
            .map_err(|e| format!("Failed writing {}: {}", STATE_FILE_NAME, e))?;
        log_line(&format!("[OK] Clean backup saved to: {}", backup_dir.display()));
    } else {
        log_line("[INFO] Existing backup found — updating localized files.");
    }

    let mut installed = 0usize;
    for (rel, expected_sha, bytes) in PAYLOAD_FILES {
        let actual = sha256::sha256_hex(bytes);
        if &actual != expected_sha {
            return Err(format!("Internal embedded payload corruption detected on '{}'", rel));
        }
        let dst = game_dir.join(rel);
        if let Some(parent) = dst.parent() {
            fs::create_dir_all(parent).map_err(|e| format!("Cannot create dir for {}: {}", rel, e))?;
        }
        fs::write(&dst, bytes).map_err(|e| format!("Write failed for {}: {}", rel, e))?;
        installed += 1;
    }

    log_line(&format!("[SUCCESS] Installed {} Arabic localization files into Portal 2!", installed));
    log_line("  - Launch Portal 2 normally from Steam (English slot replaced with Arabic).");
    log_line("  - Enable Subtitles in Audio Options for full dialogue captions.");
    log_line("  - User saves (portal2\\SAVE) were NOT touched.");
    Ok(())
}

fn copy_dir_recursive_restore(src: &Path, dst_root: &Path, backup_root: &Path, restored: &mut usize) -> Result<(), String> {
    for entry in fs::read_dir(src).map_err(|e| format!("Read backup dir failed: {}", e))? {
        let entry = entry.map_err(|e| e.to_string())?;
        let p = entry.path();
        if p.is_dir() {
            copy_dir_recursive_restore(&p, dst_root, backup_root, restored)?;
        } else {
            if p.file_name().and_then(|n| n.to_str()) == Some(STATE_FILE_NAME) {
                continue;
            }
            let rel = p.strip_prefix(backup_root).map_err(|e| e.to_string())?;
            let target = dst_root.join(rel);
            if let Some(parent) = target.parent() {
                fs::create_dir_all(parent).map_err(|e| e.to_string())?;
            }
            fs::copy(&p, &target).map_err(|e| format!("Restore failed for {:?}: {}", rel, e))?;
            *restored += 1;
        }
    }
    Ok(())
}

fn cmd_uninstall(game_dir: &Path, skip_process_check: bool) -> Result<(), String> {
    if !skip_process_check && is_portal2_running() {
        return Err("Please close Portal 2 before uninstalling the Arabic patch.".to_string());
    }
    let backup_dir = game_dir.join(BACKUP_DIR_NAME);
    let state_path = backup_dir.join(STATE_FILE_NAME);
    if !state_path.exists() {
        return Err(format!("No backup found at '{}'. Nothing to uninstall.", backup_dir.display()));
    }

    let mut restored = 0usize;
    copy_dir_recursive_restore(&backup_dir, game_dir, &backup_dir, &mut restored)?;

    let added_txt = fs::read_to_string(&state_path).unwrap_or_default();
    let mut removed = 0usize;
    for line in added_txt.lines() {
        let rel = line.trim();
        if rel.is_empty() {
            continue;
        }
        let fp = game_dir.join(rel);
        if fp.exists() {
            let _ = fs::remove_file(&fp);
            removed += 1;
        }
    }

    fs::remove_dir_all(&backup_dir).map_err(|e| format!("Could not remove backup dir: {}", e))?;
    log_line(&format!(
        "[SUCCESS] Restored {} original files and removed {} added files. Saves untouched!",
        restored, removed
    ));
    Ok(())
}

fn cmd_verify(game_dir: &Path) -> Result<(), String> {
    let mut ok = 0usize;
    let mut bad = 0usize;
    for (rel, expected_sha, _) in PAYLOAD_FILES {
        let fp = game_dir.join(rel);
        if !fp.exists() {
            log_line(&format!("[MISSING] {}", rel));
            bad += 1;
            continue;
        }
        let actual = sha256_file(&fp).map_err(|e| e.to_string())?;
        if &actual == expected_sha {
            ok += 1;
        } else {
            log_line(&format!("[MISMATCH] {} (expected {}, got {})", rel, expected_sha, actual));
            bad += 1;
        }
    }
    if bad == 0 {
        log_line(&format!("[OK] Verification passed: {}/{} localized files match exact SHA-256.", ok, PAYLOAD_FILES.len()));
        Ok(())
    } else {
        Err(format!("Verification found {} missing/mismatched files ({} OK).", bad, ok))
    }
}

fn main() {
    println!("============================================================");
    println!("  Portal 2 Arabic Localization Installer v1.0 (Rust EXE)");
    println!("  Framework: V7dt1 / axxx503 (V5) | Font: Tajawal + LibSans");
    println!("  Embedded Payload: {} files (AppID 620, Patch 2.0.0.1)", PAYLOAD_FILES.len());
    println!("============================================================\n");

    let args: Vec<String> = env::args().collect();
    let mut action: Option<&str> = None;
    let mut cli_dir: Option<String> = None;
    let mut skip_proc = false;
    let mut i = 1;
    while i < args.len() {
        match args[i].as_str() {
            "--install" | "-i" => action = Some("install"),
            "--uninstall" | "-u" => action = Some("uninstall"),
            "--verify" | "-v" => action = Some("verify"),
            "--skip-process-check" => skip_proc = true,
            "--game-dir" | "-d" => {
                if i + 1 < args.len() {
                    cli_dir = Some(args[i + 1].clone());
                    i += 1;
                }
            }
            _ => {}
        }
        i += 1;
    }

    let interactive = action.is_none();
    let chosen = if let Some(a) = action {
        a.to_string()
    } else {
        println!("Choose an action:");
        println!("  [1] Install / Update Arabic Localization");
        println!("  [2] Verify Installed Arabic Files");
        println!("  [3] Uninstall & Restore Original English Files");
        println!("  [0] Exit");
        match prompt_line("\nEnter choice [1]: ").as_str() {
            "" | "1" => "install".to_string(),
            "2" => "verify".to_string(),
            "3" => "uninstall".to_string(),
            _ => return,
        }
    };

    let result = resolve_game_dir(cli_dir).and_then(|dir| match chosen.as_str() {
        "install" => cmd_install(&dir, skip_proc),
        "uninstall" => cmd_uninstall(&dir, skip_proc),
        "verify" => cmd_verify(&dir),
        _ => Err("Unknown action".to_string()),
    });

    if let Err(e) = result {
        log_line(&format!("[ERROR] {}", e));
        if interactive {
            let _ = prompt_line("\nPress Enter to exit...");
        }
        std::process::exit(1);
    }

    if interactive {
        let _ = prompt_line("\nDone! Press Enter to exit...");
    }
}
