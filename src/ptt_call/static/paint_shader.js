// The shaders of the wet paint (ADR 0092), from Construct Design's "Wet paint" component. Four colours drift and fold into
// each other; the pointer twists the paint around it and smears it along its stroke. The physics are the component's: leave them.
export const VERT = "attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}";

export const FRAG = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
uniform vec2 u_res;
uniform float u_t;
uniform vec3 u_ptr;   // pointer x, y (0..1) and how present it is
uniform vec2 u_vel;   // its speed
uniform vec3 u_c0, u_c1, u_c2, u_c3;
uniform float u_scale;

float hash(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}

void main() {
  float asp = u_res.x / u_res.y;
  vec2 p = (gl_FragCoord.xy / u_res - .5) * vec2(asp, 1.);

  // The finger: twist the paint around the pointer, smear it along the stroke.
  vec2 m = (u_ptr.xy - .5) * vec2(asp, 1.);
  vec2 d = p - m;
  float f = exp(-dot(d, d) / .045) * u_ptr.z;
  float a = f * 2.4;
  p = m + mat2(cos(a), -sin(a), sin(a), cos(a)) * d;
  p -= u_vel * vec2(asp, 1.) * f * .35;

  p *= u_scale;
  float t = u_t * .16;

  // Fold the plane on itself, twice, so the fields have edges that curl.
  p += .26 * vec2(sin(p.y * 1.9 + t * 1.3) + .5 * sin(p.y * 3.3 - t), cos(p.x * 1.6 - t * 1.1) + .5 * cos(p.x * 2.9 + t * .7));
  p += .11 * vec2(sin(p.y * 4.7 + t * 2.1), cos(p.x * 4.1 - t * 1.7));
  p += .05 * vec2(sin(p.y * 9.1 - t * 2.6), cos(p.x * 8.3 + t * 2.2));

  // Four wells of colour, each on its own slow orbit.
  vec2 q0 = vec2(-.62,  .30) + .30 * vec2(sin(t * 1.10), cos(t * .90));
  vec2 q1 = vec2( .10, -.05) + .34 * vec2(cos(t * .80 + 1.), sin(t * 1.20 + 2.));
  vec2 q2 = vec2( .58,  .34) + .26 * vec2(sin(t * .95 + 4.), cos(t * .70 + 1.));
  vec2 q3 = vec2( .30, -.50) + .30 * vec2(cos(t * 1.05 + 3.), sin(t * .85 + 5.));
  float w0 = 1. / pow(dot(p - q0, p - q0) + .012, 1.7) * 1.5;
  float w1 = 1. / pow(dot(p - q1, p - q1) + .012, 1.7);
  float w2 = 1. / pow(dot(p - q2, p - q2) + .012, 1.7) * .55;
  float w3 = 1. / pow(dot(p - q3, p - q3) + .012, 1.7) * .7;
  vec3 col = (u_c0 * w0 + u_c1 * w1 + u_c2 * w2 + u_c3 * w3) / (w0 + w1 + w2 + w3);

  // A whisper of grain, so the long gradients never band.
  col += (hash(gl_FragCoord.xy) - .5) * .022;
  gl_FragColor = vec4(col, 1.);
}
`;
