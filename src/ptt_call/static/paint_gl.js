// The WebGL side of the wet paint (ADR 0092): one triangle that covers the canvas and one fragment shader. No library.
import { FRAG, VERT } from "./paint_shader.js";

function compile(gl, type, source) {
  const shader = gl.createShader(type);
  if (!shader) return null;
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  return gl.getShaderParameter(shader, gl.COMPILE_STATUS) ? shader : null;
}

function link(gl) {
  const vs = compile(gl, gl.VERTEX_SHADER, VERT), fs = compile(gl, gl.FRAGMENT_SHADER, FRAG), program = gl.createProgram();
  if (!vs || !fs || !program) return null;
  gl.attachShader(program, vs);
  gl.attachShader(program, fs);
  gl.linkProgram(program);
  return gl.getProgramParameter(program, gl.LINK_STATUS) ? program : null;
}

function triangle(gl, program) {
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const at = gl.getAttribLocation(program, "a");
  gl.enableVertexAttribArray(at);
  gl.vertexAttribPointer(at, 2, gl.FLOAT, false, 0, 0);
}

function put(gl, place, value) {
  if (!place) return;
  if (typeof value === "number") gl.uniform1f(place, value);
  else if (value.length === 2) gl.uniform2f(place, value[0], value[1]);
  else gl.uniform3f(place, value[0], value[1], value[2]);
}

/** A drawing handle, or null when the browser refuses WebGL (the CSS gradient behind the canvas then stays). */
export function openGl(canvas) {
  const gl = canvas.getContext("webgl", { antialias: false, alpha: false, depth: false, stencil: false, powerPreference: "low-power" });
  const program = gl && link(gl);
  if (!gl || !program) return null;
  triangle(gl, program);
  const places = new Map();
  const place = (name) => (places.has(name) ? places.get(name) : places.set(name, gl.getUniformLocation(program, name)).get(name));
  return {
    size: (w, h) => gl.viewport(0, 0, w, h),
    draw(values) {
      for (const name in values) put(gl, place(name), values[name]);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    },
  };
}
