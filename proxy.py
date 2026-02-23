import json
import uvicorn
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse, Response
from datetime import datetime, timezone
from tracker import _db

UPSTREAM = "https://api.anthropic.com"
PORT = 8888

app = FastAPI()

_STRIP_REQ  = {"host", "content-length", "transfer-encoding"}
_STRIP_RESP = {"content-encoding", "transfer-encoding", "content-length"}


def _log(model, input_tokens, output_tokens):
    with _db() as conn:
        conn.execute(
            "INSERT INTO usage (ts, model, input_tokens, output_tokens) VALUES (?, ?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), model, input_tokens, output_tokens),
        )
        conn.commit()
    print(f"  logged: {model}  in={input_tokens:,}  out={output_tokens:,}")


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
async def proxy(request: Request, path: str):
    url = f"{UPSTREAM}/{path}"
    headers = {k: v for k, v in request.headers.items() if k.lower() not in _STRIP_REQ}
    body = await request.body()

    try:
        body_json = json.loads(body) if body else {}
    except Exception:
        body_json = {}

    is_streaming = body_json.get("stream", False)
    client = httpx.AsyncClient(timeout=300.0)

    if is_streaming:
        req = client.build_request(request.method, url, headers=headers, content=body)
        upstream = await client.send(req, stream=True)

        async def generate():
            input_tokens = 0
            output_tokens = 0
            model = body_json.get("model", "unknown")
            buf = ""
            try:
                async for chunk in upstream.aiter_bytes():
                    yield chunk
                    try:
                        buf += chunk.decode("utf-8", errors="ignore")
                        lines = buf.split("\n")
                        buf = lines[-1]  # hold back incomplete last line
                        for line in lines[:-1]:
                            if not line.startswith("data: "):
                                continue
                            payload = line[6:].strip()
                            if payload in ("[DONE]", ""):
                                continue
                            event = json.loads(payload)
                            if event.get("type") == "message_start":
                                msg = event.get("message", {})
                                model = msg.get("model", model)
                                input_tokens = msg.get("usage", {}).get("input_tokens", 0)
                            elif event.get("type") == "message_delta":
                                output_tokens = event.get("usage", {}).get("output_tokens", 0)
                    except Exception:
                        pass
            finally:
                await upstream.aclose()
                await client.aclose()
                if input_tokens or output_tokens:
                    _log(model, input_tokens, output_tokens)

        resp_headers = {k: v for k, v in upstream.headers.items() if k.lower() not in _STRIP_RESP}
        return StreamingResponse(
            generate(),
            status_code=upstream.status_code,
            headers=resp_headers,
            media_type="text/event-stream",
        )

    else:
        response = await client.request(request.method, url, headers=headers, content=body)
        await client.aclose()
        try:
            data = response.json()
            model = data.get("model", body_json.get("model", "unknown"))
            usage = data.get("usage", {})
            if usage:
                _log(model, usage.get("input_tokens", 0), usage.get("output_tokens", 0))
        except Exception:
            pass
        resp_headers = {k: v for k, v in response.headers.items() if k.lower() not in _STRIP_RESP}
        return Response(
            content=response.content,
            status_code=response.status_code,
            headers=resp_headers,
        )


if __name__ == "__main__":
    print(f"Proxy listening on http://localhost:{PORT}")
    print(f"Run Claude Code with: ANTHROPIC_BASE_URL=http://localhost:{PORT} claude")
    print()
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
