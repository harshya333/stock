import { NextResponse, type NextRequest } from "next/server";

const DEFAULT_BACKEND_PORT = 8000;

function parseBackendTarget(searchParams: URLSearchParams) {
  const raw = searchParams.get("XTransformPort") ?? "";
  if (!raw) {
    return { port: DEFAULT_BACKEND_PORT, path: "/" };
  }

  const [portSegment, ...pathParts] = raw.split("/");
  const port = Number(portSegment) || DEFAULT_BACKEND_PORT;
  const path = pathParts.length ? `/${pathParts.join("/")}` : "/";
  return { port, path };
}

export async function GET(req: NextRequest) {
  const { port, path } = parseBackendTarget(req.nextUrl.searchParams);
  const backendUrl = `http://127.0.0.1:${port}${path}`;

  try {
    const response = await fetch(backendUrl, {
      method: req.method,
      headers: req.headers,
    });

    const headers = new Headers(response.headers);
    headers.set("x-proxy-served-by", "nextjs-trading-signal-proxy");

    const body = await response.arrayBuffer();
    return new NextResponse(body, {
      status: response.status,
      statusText: response.statusText,
      headers,
    });
  } catch (error) {
    return NextResponse.json(
      { error: "Backend service unavailable", details: String(error) },
      { status: 502 }
    );
  }
}
