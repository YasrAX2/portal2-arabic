use std::env;
use std::fs::{self, File};
use std::io::Write;
use std::path::{Path, PathBuf};

fn escape_rs(s: &str) -> String {
    s.replace('\\', "\\\\").replace('"', "\\\"")
}

// Minimal JSON string-map parser tailored for manifest.json (no external crates required!)
fn parse_payload_files(manifest: &str) -> Vec<(String, String)> {
    let mut out = Vec::new();
    let idx = manifest.find("\"payload_files\"").expect("payload_files missing");
    let arr_start = manifest[idx..].find('[').unwrap() + idx + 1;
    let arr_end = manifest[arr_start..].find(']').unwrap() + arr_start;
    let slice = &manifest[arr_start..arr_end];

    let mut pos = 0;
    while let Some(o_start_rel) = slice[pos..].find('{') {
        let o_start = pos + o_start_rel + 1;
        let o_end = slice[o_start..].find('}').unwrap() + o_start;
        let obj = &slice[o_start..o_end];

        let r_idx = obj.find("\"rel\"").expect("rel missing") + 5;
        let rc = obj[r_idx..].find(':').unwrap() + r_idx + 1;
        let rq1 = obj[rc..].find('"').unwrap() + rc + 1;
        let mut rq2 = rq1;
        let bytes = obj.as_bytes();
        while rq2 < bytes.len() {
            if bytes[rq2] == b'"' && bytes[rq2 - 1] != b'\\' {
                break;
            }
            rq2 += 1;
        }
        let rel = obj[rq1..rq2].replace("\\\\", "\\");

        let s_idx = obj.find("\"sha256\"").expect("sha256 missing") + 8;
        let sc = obj[s_idx..].find(':').unwrap() + s_idx + 1;
        let sq1 = obj[sc..].find('"').unwrap() + sc + 1;
        let sq2 = obj[sq1..].find('"').unwrap() + sq1;
        let sha = obj[sq1..sq2].to_uppercase();

        out.push((rel, sha));
        pos = o_end + 1;
    }
    out
}

fn parse_original_hashes(manifest: &str) -> Vec<(String, String)> {
    let mut out = Vec::new();
    let start = manifest.find("\"original_hashes\"").expect("original_hashes missing");
    let end = manifest.find("\"payload_files\"").expect("payload_files missing");
    let slice = &manifest[start..end];
    let mut pos = 0;
    while let Some(sha_pos) = slice[pos..].find("\"sha256\"") {
        let abs = pos + sha_pos;
        // Walk backwards to find the nearest key before '{'
        let prefix = &slice[..abs];
        let brace = prefix.rfind('{').unwrap();
        let key_part = &prefix[..brace];
        let colon = key_part.rfind(':').unwrap();
        let before_colon = key_part[..colon].trim_end();
        let k_end = before_colon.len() - 1;
        let bytes = before_colon.as_bytes();
        let mut k_start = k_end;
        while k_start > 0 {
            if bytes[k_start - 1] == b'"' && (k_start < 2 || bytes[k_start - 2] != b'\\') {
                break;
            }
            k_start -= 1;
        }
        let rel = before_colon[k_start..k_end].replace("\\\\", "\\");

        let after_s = &slice[abs + 8..];
        let sc1 = after_s.find(':').unwrap();
        let sq1 = after_s[sc1..].find('"').unwrap() + sc1 + 1;
        let sq2 = after_s[sq1..].find('"').unwrap() + sq1;
        let sha = after_s[sq1..sq2].to_uppercase();

        out.push((rel, sha));
        pos = abs + 8 + sq2;
    }
    out
}

fn main() {
    let manifest_dir = PathBuf::from(env::var("CARGO_MANIFEST_DIR").unwrap());
    let payload_dir = manifest_dir.parent().unwrap().join("package").join("payload");
    let manifest_path = payload_dir.join("manifest.json");
    let manifest_txt = fs::read_to_string(&manifest_path).expect("read manifest.json");

    let payload_files = parse_payload_files(&manifest_txt);
    let orig_hashes = parse_original_hashes(&manifest_txt);
    assert!(!payload_files.is_empty(), "No payload files parsed!");
    assert!(!orig_hashes.is_empty(), "No original hashes parsed!");

    let out_dir = PathBuf::from(env::var("OUT_DIR").unwrap());
    let dest = out_dir.join("embedded_data.rs");
    let mut f = File::create(&dest).unwrap();

    writeln!(f, "pub const PAYLOAD_FILES: &[(&str, &str, &[u8])] = &[").unwrap();
    for (rel, sha) in &payload_files {
        let abs = payload_dir.join(rel);
        assert!(Path::new(&abs).exists(), "Missing payload file: {:?}", abs);
        writeln!(
            f,
            "    (\"{}\", \"{}\", include_bytes!(\"{}\")),",
            escape_rs(rel),
            escape_rs(sha),
            escape_rs(abs.to_str().unwrap())
        )
        .unwrap();
    }
    writeln!(f, "];\n").unwrap();

    writeln!(f, "pub const ORIGINAL_HASHES: &[(&str, &str)] = &[").unwrap();
    for (rel, sha) in &orig_hashes {
        writeln!(f, "    (\"{}\", \"{}\"),", escape_rs(rel), escape_rs(sha)).unwrap();
    }
    writeln!(f, "];\n").unwrap();

    println!("cargo:rerun-if-changed={}", manifest_path.display());
    for (rel, _) in &payload_files {
        println!("cargo:rerun-if-changed={}", payload_dir.join(rel).display());
    }
}
