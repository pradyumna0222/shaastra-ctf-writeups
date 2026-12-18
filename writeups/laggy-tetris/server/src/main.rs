use axum::{extract::State, response::IntoResponse, http::StatusCode, routing::post, Json, Router};
use hmac::{Hmac, Mac};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use sha2::Sha256;
use std::{
    collections::HashMap,
    sync::{Arc, Mutex},
    time::{SystemTime, UNIX_EPOCH},
};
use tower_http::services::ServeDir;

type HmacSha = Hmac<Sha256>;
type ApiErr = (StatusCode, Json<Value>);

struct Cfg {
    token_secret: Vec<u8>,
    flag: String, // static flag, the same for every team (FLAG env, from deploy/secrets/flags/laggy-tetris.env)
    /// nonce -> (issued_ms, committed windows). A window, once submitted, can never be rewritten,
    /// so /api/play cannot be used as an oracle for upcoming pieces.
    sessions: Mutex<HashMap<String, (u64, Vec<String>)>>,
}

/// Every error is JSON: {error: human message, code: stable id, fault: "you" | "server"}.
fn err(status: StatusCode, code: &str, msg: impl Into<String>) -> ApiErr {
    let fault = if status.is_server_error() { "server" } else { "you" };
    (status, Json(json!({ "error": msg.into(), "code": code, "fault": fault })))
}

/// JSON body extractor whose failures are friendly JSON instead of plain text.
struct Jv<T>(T);

#[axum::async_trait]
impl<S, T> axum::extract::FromRequest<S> for Jv<T>
where
    T: serde::de::DeserializeOwned,
    S: Send + Sync,
{
    type Rejection = ApiErr;
    async fn from_request(req: axum::extract::Request, state: &S) -> Result<Self, ApiErr> {
        use axum::extract::rejection::JsonRejection as R;
        match Json::<T>::from_request(req, state).await {
            Ok(Json(v)) => Ok(Jv(v)),
            Err(R::MissingJsonContentType(_)) => Err(err(
                StatusCode::UNSUPPORTED_MEDIA_TYPE,
                "bad_content_type",
                "send the request with the header Content-Type: application/json",
            )),
            Err(R::JsonSyntaxError(e)) => Err(err(
                StatusCode::BAD_REQUEST,
                "bad_json",
                format!("the request body is not valid JSON ({})", e.body_text()),
            )),
            Err(R::JsonDataError(e)) => Err(err(
                StatusCode::UNPROCESSABLE_ENTITY,
                "bad_body",
                format!("the JSON has the wrong shape or missing fields ({})", e.body_text()),
            )),
            Err(R::BytesRejection(e)) if e.status() == StatusCode::PAYLOAD_TOO_LARGE => Err(err(
                StatusCode::PAYLOAD_TOO_LARGE,
                "too_large",
                "the request body is too large (limit 16 KB)",
            )),
            Err(e) => Err(err(StatusCode::BAD_REQUEST, "bad_request", format!("could not read the request: {}", e.body_text()))),
        }
    }
}

fn now_ms() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_millis() as u64
}

fn mac(key: &[u8], msg: &str) -> HmacSha {
    let mut m = HmacSha::new_from_slice(key).unwrap();
    m.update(msg.as_bytes());
    m
}

// ---- token: nonce.issued_ms.sig ; the seed is derived, never exposed ----

fn make_token(c: &Cfg) -> String {
    let mut nonce = [0u8; 16];
    getrandom::getrandom(&mut nonce).unwrap();
    let body = format!("{}.{}", hex::encode(nonce), now_ms());
    let sig = hex::encode(mac(&c.token_secret, &format!("tok|{body}")).finalize().into_bytes());
    format!("{body}.{sig}")
}

struct Session {
    nonce: String,
    issued: u64,
    seed: [u8; 16],
}

fn open_token(c: &Cfg, token: &str) -> Result<Session, ApiErr> {
    let malformed = || err(StatusCode::BAD_REQUEST, "malformed_token", "the session token is malformed; use the token returned by /api/start exactly as given");
    if token.len() > 512 {
        return Err(malformed());
    }
    let parts: Vec<&str> = token.split('.').collect();
    if parts.len() != 3 {
        return Err(malformed());
    }
    let body = format!("{}.{}", parts[0], parts[1]);
    let sig = hex::decode(parts[2]).map_err(|_| malformed())?;
    mac(&c.token_secret, &format!("tok|{body}"))
        .verify_slice(&sig)
        .map_err(|_| err(StatusCode::UNAUTHORIZED, "invalid_token", "the session token's signature is invalid; it was modified or was not issued by this server"))?;
    let issued: u64 = parts[1].parse().map_err(|_| malformed())?;
    let full = mac(&c.token_secret, &format!("seed|{body}")).finalize().into_bytes();
    let mut seed = [0u8; 16];
    seed.copy_from_slice(&full[..16]);
    Ok(Session { nonce: parts[0].to_string(), issued, seed })
}

// ---- endpoints ----

/// POST /api/start with any JSON object (e.g. `{}`); fields are ignored. No team identity: the flag is static,
/// and nginx rate-limits /api/ per IP.
async fn start(State(c): State<Arc<Cfg>>, Jv(_): Jv<Value>) -> Result<Json<Value>, ApiErr> {
    let token = make_token(&c);
    let s = open_token(&c, &token)?;
    let (_, deal, scores) = engine::Game::new(s.seed);
    Ok(Json(json!({
        "token": token,
        "deal": String::from_utf8(deal).unwrap(),
        "scores": scores,
        "window_ms": engine::WINDOW_MS,
        "max_windows": engine::MAX_WINDOWS,
        "target_lines": engine::TARGET_LINES,
        "max_actions": engine::MAX_ACTIONS_PER_WINDOW,
    })))
}

#[derive(Deserialize)]
struct PlayReq {
    token: String,
    windows: Vec<String>,
}

#[derive(Serialize)]
struct Cell(i32, i32);

async fn play(State(c): State<Arc<Cfg>>, Jv(r): Jv<PlayReq>) -> Result<Json<Value>, ApiErr> {
    let s = open_token(&c, &r.token)?;
    engine::check_windows(&r.windows).map_err(|e| err(StatusCode::BAD_REQUEST, "bad_windows", e))?;
    // Window k may only be submitted once its 2s lag period has elapsed (small jitter allowance),
    // and the whole run must finish within the 30s budget plus a grace period.
    let elapsed = now_ms().saturating_sub(s.issued);
    let need = r.windows.len() as u64 * engine::WINDOW_MS;
    if elapsed + 500 < need {
        let wait = need - 500 - elapsed;
        return Err(err(
            StatusCode::TOO_EARLY,
            "too_early",
            format!(
                "you submitted {} window(s) but only {} have been flushed so far; each window takes {} ms. Wait about {} ms and resend",
                r.windows.len(),
                (elapsed + 500) / engine::WINDOW_MS,
                engine::WINDOW_MS,
                wait
            ),
        ));
    }
    if elapsed > engine::MAX_WINDOWS as u64 * engine::WINDOW_MS + 15_000 {
        return Err(err(StatusCode::GONE, "session_expired", "this session has expired (too much time passed); press Start / call /api/start to begin a new one"));
    }
    {
        let mut m = c.sessions.lock().unwrap_or_else(|e| e.into_inner());
        if m.len() > 500_000 && !m.contains_key(&s.nonce) {
            return Err(err(StatusCode::SERVICE_UNAVAILABLE, "busy", "the server is busy right now; this is not your fault, try again in a few seconds"));
        }
        let e = m.entry(s.nonce.clone()).or_insert((s.issued, Vec::new()));
        if let Some(i) = (0..e.1.len()).find(|&i| r.windows.get(i) != Some(&e.1[i])) {
            return Err(err(
                StatusCode::CONFLICT,
                "history_changed",
                format!(
                    "window {} was already submitted and cannot be changed or removed; resend your earlier windows exactly, then add new ones",
                    i + 1
                ),
            ));
        }
        if r.windows.len() > e.1.len() {
            e.1 = r.windows.clone();
        }
    }
    let g = engine::replay(s.seed, &r.windows);
    let mut rows = Vec::new();
    for y in 0..engine::H {
        let row: String = g.board[y]
            .iter()
            .map(|&v| match v {
                0 => '.',
                8 => '#',
                k => engine::PIECES[k as usize - 1] as char,
            })
            .collect();
        rows.push(row);
    }
    let cur: Vec<Cell> = engine::Game::piece_cells(&g.cur).iter().map(|&(x, y)| Cell(x, y)).collect();
    let status = match g.status {
        engine::Status::Playing => "playing",
        engine::Status::Won => "won",
        engine::Status::Lost => "lost",
    };
    let mut out = json!({
        "status": status,
        "lines": g.lines,
        "windows": g.windows,
        "board": rows,
        "cur": cur,
        "cur_kind": (engine::PIECES[g.cur.kind] as char).to_string(),
    });
    if g.status == engine::Status::Lost {
        out["reason"] = json!(g.reason);
    }
    if g.status == engine::Status::Won {
        out["flag"] = json!(c.flag);
    }
    Ok(Json(out))
}

async fn method_not_allowed() -> ApiErr {
    err(StatusCode::METHOD_NOT_ALLOWED, "method_not_allowed", "use POST with a JSON body for this endpoint")
}

async fn api_not_found() -> ApiErr {
    err(StatusCode::NOT_FOUND, "no_such_endpoint", "no such endpoint; the API has POST /api/start and POST /api/play")
}

#[tokio::main]
async fn main() {
    let dev = std::env::var("DEV").is_ok();
    let need = |k: &str, dflt: &str| match std::env::var(k) {
        Ok(v) => v.into_bytes(),
        Err(_) if dev => dflt.as_bytes().to_vec(),
        Err(_) => panic!("{k} must be set"),
    };
    let cfg = Arc::new(Cfg {
        token_secret: need("TOKEN_SECRET", "dev-token-secret"),
        flag: String::from_utf8(need("FLAG", "Shaastra{dev_flag}")).expect("FLAG must be UTF-8"),
        sessions: Mutex::new(HashMap::new()),
    });
    {
        let c = cfg.clone();
        tokio::spawn(async move {
            loop {
                tokio::time::sleep(std::time::Duration::from_secs(30)).await;
                let cutoff = now_ms().saturating_sub(120_000);
                c.sessions.lock().unwrap_or_else(|e| e.into_inner()).retain(|_, v| v.0 > cutoff);
            }
        });
    }
    let web = std::env::var("WEB_DIR").unwrap_or_else(|_| "web".into());
    let app = Router::new()
        .route("/api/start", post(start).fallback(method_not_allowed))
        .route("/api/play", post(play).fallback(method_not_allowed))
        .route("/api/*rest", axum::routing::any(api_not_found))
        .layer(tower_http::catch_panic::CatchPanicLayer::custom(|_| {
            let (st, body) = err(StatusCode::INTERNAL_SERVER_ERROR, "internal", "internal server error; this is not your fault, please try again and tell the organisers if it keeps happening");
            (st, body).into_response()
        }))
        .fallback_service(ServeDir::new(web))
        .layer(tower_http::compression::CompressionLayer::new())
        .layer(axum::extract::DefaultBodyLimit::max(16 * 1024))
        .with_state(cfg);
    let addr = std::env::var("BIND").unwrap_or_else(|_| "0.0.0.0:8080".into());
    let l = tokio::net::TcpListener::bind(&addr).await.unwrap();
    axum::serve(l, app).await.unwrap();
}
