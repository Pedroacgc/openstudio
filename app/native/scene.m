/* Draws solid things with the graphics card, into a texture that the window shows as a picture.
 * It knows nothing about tape machines: shapes, places, materials and light come from Blood
 * (`app/solid.blood` and `app/reel.blood`). macOS only; elsewhere the window draws flat controls. */
#import <AppKit/AppKit.h>
#import <CoreText/CoreText.h>
#import <Metal/Metal.h>
#include <stdatomic.h>

enum { MESHES = 160, PRINTS = 64, OUTS = 4, ITEM = 32, FRAME = 128, SHADOW = 2048, SAMPLES = 4 };

static NSString *const CODE = @
"#include <metal_stdlib>\n"
"using namespace metal;\n"
"struct Frame { float4x4 vp; float4x4 lvp; float4 eye; float4 key; float4 misc; float4 size; float4 occ[20]; };\n"
"struct Item { float4 head; float4 r0; float4 r1; float4 r2; float4 base; float4 look; float4 glow; float4 more; };\n"
"struct V { float4 pos [[position]]; float3 p; float3 n; float3 l; float3 ln; float2 uv; };\n"
"static float3 place(constant Item &m, float3 q) { float4 h = float4(q, 1); return float3(dot(m.r0, h), dot(m.r1, h), dot(m.r2, h)); }\n"
"static float3 turn(constant Item &m, float3 q) { return float3(dot(m.r0.xyz, q), dot(m.r1.xyz, q), dot(m.r2.xyz, q)); }\n"
"vertex V solid_v(uint i [[vertex_id]], const device packed_float3 *d [[buffer(0)]], const device float *f [[buffer(1)]], constant Frame &u [[buffer(2)]], constant Item &m [[buffer(3)]]) {\n"
"  const device float *q = f + i * 8; V o; float3 a = float3(q[0], q[1], q[2]), n = float3(q[3], q[4], q[5]);\n"
"  o.p = place(m, a); o.n = turn(m, n); o.l = a; o.ln = n; o.uv = float2(q[6], q[7]); o.pos = u.vp * float4(o.p, 1); return o; }\n"
"vertex float4 shade_v(uint i [[vertex_id]], const device float *f [[buffer(1)]], constant Frame &u [[buffer(2)]], constant Item &m [[buffer(3)]]) {\n"
"  const device float *q = f + i * 8; return u.lvp * float4(place(m, float3(q[0], q[1], q[2])), 1); }\n"
"static float hash(float3 p) { p = fract(p * float3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }\n"
"static float cloud(float3 p) { float3 i = floor(p), f = fract(p); f = f * f * (3 - 2 * f);\n"
"  float4 a = float4(hash(i), hash(i + float3(1,0,0)), hash(i + float3(0,1,0)), hash(i + float3(1,1,0)));\n"
"  float4 b = float4(hash(i + float3(0,0,1)), hash(i + float3(1,0,1)), hash(i + float3(0,1,1)), hash(i + float3(1,1,1)));\n"
"  float4 c = mix(a, b, f.z); float2 d = mix(c.xz, c.yw, f.x); return mix(d.x, d.y, f.y); }\n"
/* A lamp with a flat white front, seen in the direction r from p, blurred as rough surfaces do. */
"static float lamp(float3 p, float3 r, float3 at, float3 x, float3 y, float2 h, float rough) {\n"
"  float3 n = cross(x, y); float k = dot(r, n); if (abs(k) < 1e-4) return 0; float t = dot(at - p, n) / k; if (t <= 0) return 0;\n"
"  float3 q = p + r * t - at; float b = (.03 + rough * 1.25) * t * .55; float2 d = float2(abs(dot(q, x)), abs(dot(q, y))) - h;\n"
"  float2 c = 1 - smoothstep(-b, b, d); float2 e = h / (h + b * .55); return c.x * c.y * e.x * e.y; }\n"
"static float3 room(float3 p, float3 r, float rough) {\n"
"  float3 c = mix(float3(.035, .036, .040), float3(.34, .35, .38), smoothstep(-.75, .9, r.y)) * (.30 + .70 * smoothstep(-.3, .8, r.z));\n"
"  c += float3(1., .965, .91) * 6.6 * lamp(p, r, float3(-2.6, 5.0, 4.2), float3(1,0,0), normalize(float3(0, .62, -.78)), float2(2.6, 1.0), rough);\n"
"  c += float3(.62, .78, 1.) * 2.6 * lamp(p, r, float3(-6.5, .6, 3.2), normalize(float3(.42, 0, .91)), float3(0,1,0), float2(.7, 3.2), rough);\n"
"  c += float3(1., .74, .48) * 2.4 * lamp(p, r, float3(6.6, 1.2, 3.4), normalize(float3(.45, 0, -.89)), float3(0,1,0), float2(.8, 3.0), rough);\n"
"  c += float3(.9, .95, 1.) * .80 * lamp(p, r, float3(-1.2, -2.4, 9.5), float3(1,0,0), float3(0,1,0), float2(4.2, 2.0), rough + .20);\n"
"  return c; }\n"
"static float dusk(float3 p, float3 n, constant Frame &u, depth2d<float> map) {\n"
"  constexpr sampler s(filter::linear, address::clamp_to_edge, compare_func::less_equal);\n"
"  float4 q = u.lvp * float4(p + n * .012, 1); float2 t = q.xy * float2(.5, -.5) + .5; if (any(t < 0) || any(t > 1)) return 1; float z = q.z - .0012;\n"
"  float a = hash(p * 911.) * 6.283; float2x2 m = float2x2(cos(a), sin(a), -sin(a), cos(a)); float sum = 0;\n"
"  for (int i = 0; i < 14; i++) { float r = sqrt((i + .5) / 14.), b = i * 2.39996; sum += map.sample_compare(s, t + m * float2(cos(b), sin(b)) * r * float2(.0062, .0098), z); }\n"
"  return sum / 14.; }\n"
/* Round things close above a surface keep the light of the room from it. */
"static float near(float3 p, float3 n, constant Frame &u) { float a = 1; int c = int(u.misc.w);\n"
"  for (int i = 0; i < c; i++) { float4 o = u.occ[i]; float3 d = float3(o.xy - p.xy, max(.02, o.z - p.z)); if (o.z < p.z - .01) continue; float far = max(0., length(d.xy) - o.w); float h = d.z; a *= 1 - .62 * saturate(n.z) * (h / (h + .02)) * exp(-far * 9. - h * 1.8); }\n"
"  return a; }\n"
"struct Out { float4 c [[color(0)]]; };\n"
"fragment Out solid_f(V v [[stage_in]], bool front [[front_facing]], constant Frame &u [[buffer(2)]], constant Item &m [[buffer(3)]], depth2d<float> map [[texture(0)]], texture2d<float> ink [[texture(1)]]) {\n"
"  constexpr sampler s(filter::linear, mip_filter::linear, max_anisotropy(8), address::clamp_to_edge);\n"
"  int kind = int(m.head.y + .5), tex = int(m.head.z + .5);\n"
"  float3 n = normalize(v.n), e = normalize(u.eye.xyz - v.p); if (dot(n, e) < 0 && !front) n = -n;\n"
"  float3 base = m.base.rgb, glow = m.glow.rgb; float metal = m.base.w, rough = m.look.x, coat = m.look.y; float3 bend = 0; float4 paint = 0; float wide = 0, ao = near(v.p, n, u);\n"
"  if (tex > 0) { float4 t = ink.sample(s, v.uv); float a = t.a; float3 c = a > .001 ? t.rgb / a : float3(0);\n"
"    if (kind == 6) base = mix(base, c, a); else paint = float4(c, saturate(a * 1.06)); }\n"
"  float2 flat = v.l.xy; float rad = length(flat);\n"
/* Grain goes along with what is moved or made smaller as a whole, and fades before it is too fine to see. */
"  float3 gp = m.more.w > 0 ? v.p * m.more.w + float3(m.more.yz, 0) : v.p; float fine = m.more.w > 1 ? 1 / (m.more.w * m.more.w) : 1;\n"
"  if (kind == 1 && abs(v.ln.z) > .3) { float3 q = rad > 1e-4 ? float3(flat / rad, 0) : float3(1,0,0); bend = turn(m, q); wide = m.look.z; float g = hash(float3(floor(rad * 900.), 3, 7)); rough += (g - .5) * .05; base *= .94 + .1 * g; }\n"
"  if (kind == 2) { bend = float3(0,1,0); wide = m.look.z; float g = mix(.5, cloud(float3(gp.x * 3., gp.y * 420., 1)) * .6 + hash(float3(floor(gp.y * 700.), 1, 2)) * .4, fine); base *= .9 + .18 * g; rough += (g - .5) * .06; }\n"
"  if (kind == 3) { float r = rad * m.more.x; float g = cloud(float3(r * 620., 0, 5)) * .55 + cloud(float3(r * 90., 1, 3)) * .45; float a = atan2(flat.y, flat.x); float wind = cloud(float3(cos(a) * 1.6, sin(a) * 1.6, r * 7.)); base *= .7 + .55 * g; base *= .86 + .28 * wind;\n"
"    if (abs(v.ln.z) > .3) { bend = turn(m, float3(flat / max(rad, 1e-4), 0)); wide = .42; } rough += (g - .5) * .1; }\n"
"  if (kind == 4) { float3 q = m.look.z > 0 ? gp.yxz : gp; float w = cloud(float3(q.x * 9., q.y * 1.1, q.z * 9.)) * 2.4 + cloud(float3(q.x * 40., q.y * 2.6, q.z * 40.)) * .5; float ring = .5 + .5 * sin(w * 9. + q.x * 30. + q.z * 18.); float pore = smoothstep(.72, .9, cloud(float3(q.x * 210., q.y * 9., q.z * 210.)));\n"
"    base = mix(float3(.040, .0155, .0070), float3(.125, .052, .0215), ring * .75 + .2 * cloud(q * 3.)); base *= 1 - .5 * pore; rough = .42 + .2 * pore; }\n"
"  if (kind == 5) { float3 q = gp * 190.; float a = cloud(q), b = cloud(q + float3(1.7, 0, 0)), c = cloud(q + float3(0, 1.7, 0)); n = normalize(n + float3(a - b, a - c, 0) * .11 * fine); base *= .93 + .14 * a; }\n"
"  if (kind == 7) { float r = rad; float a = atan2(flat.y, flat.x); float g = step(.5, fract(a * 6. / 6.2831853)); base *= .8 + .2 * g; (void)r; }\n"
"  float3 k = normalize(u.key.xyz); float lit = dusk(v.p, n, u, map); float nl = saturate(dot(n, k)), nv = max(.03, dot(n, e));\n"
"  float3 f0 = mix(float3(.04), base, metal);\n"
"  float3 spec = 0; float total = 0; int taps = wide > 0 ? 9 : 1; float mix_r = clamp(rough, .02, 1.);\n"
"  for (int i = 0; i < taps; i++) { float x = taps == 1 ? 0 : (i - 4) / 4.; float w = exp(-x * x * 2.2); float3 h = normalize(n + bend * x * wide); spec += room(v.p, reflect(-e, h), mix_r) * w; total += w; }\n"
"  spec /= total; float3 fr = f0 + (max(float3(1 - mix_r), f0) - f0) * pow(1 - nv, 5.);\n"
"  float3 h = normalize(k + e); float a2 = pow(max(.06, mix_r), 4.), nh = saturate(dot(n, h)); float dd = nh * nh * (a2 - 1) + 1; float ggx = min(60., a2 / (3.14159 * dd * dd));\n"
"  float3 keyc = float3(1., .955, .89) * u.key.w;\n"
"  float3 sky = mix(float3(.045, .042, .046), float3(.17, .18, .21), n.y * .5 + .5) + float3(.10, .10, .105) * saturate(n.z);\n"
"  float3 diff = base * (1 - metal) * (keyc * nl * lit + sky * ao);\n"
"  float hide = mix(1., .45 + .55 * lit, .65) * mix(1., ao, .75);\n"
"  float3 c = diff + spec * fr * hide + keyc * nl * lit * ggx * fr * .22 * (wide > 0 ? .25 : 1.);\n"
"  c = mix(c, paint.rgb * (keyc * nl * lit + sky * ao + m.glow.w) + .012 * hide, paint.a);\n"
"  if (coat > 0) { float cf = .04 + .96 * pow(1 - nv, 5.); c = c * (1 - cf * coat) + room(v.p, reflect(-e, normalize(v.n)), .03) * cf * coat * hide; }\n"
"  if (kind == 6) { float2 q = v.uv - float2(.5, 1.12); float l = exp(-dot(q, q) * float2(1.35).x); c = diff * .35 + base * float3(1., .80, .52) * m.glow.w * (.20 + .62 * l); }\n"
"  c += glow;\n"
"  if (kind == 10) return { float4(m.glow.rgb * (tex > 0 ? ink.sample(s, v.uv).a : 1.), 0) };\n"
"  if (kind == 8) { float cf = .045 + .955 * pow(1 - nv, 5.); float3 q = room(v.p, reflect(-e, n), .015) * cf * 1.15; return { float4(q + base * .02, min(.9, cf + .02)) }; }\n"
"  if (kind == 9) { float l = saturate(1 - length(v.uv - .5) * 2.); return { float4(glow * l * l, 0) }; }\n"
"  return { float4(c, 1) }; }\n"
"struct Q { float4 pos [[position]]; float2 uv; };\n"
"vertex Q full_v(uint i [[vertex_id]]) { float2 p = float2(float((i << 1) & 2), float(i & 2)); Q o; o.pos = float4(p * 2 - 1, 0, 1); o.uv = float2(p.x, 1 - p.y); return o; }\n"
"fragment float4 back_f(Q q [[stage_in]], constant Frame &u [[buffer(2)]]) { float2 p = q.uv - float2(.5, .42); p.x *= u.size.x / u.size.y * .55; float g = exp(-dot(p, p) * 2.6); return float4(mix(float3(.006, .0065, .008), float3(.050, .051, .058), g), 1); }\n"
"fragment float4 pick_f(Q q [[stage_in]], texture2d<float> a [[texture(0)]]) { constexpr sampler s(filter::linear, address::clamp_to_edge); float2 t = 1. / float2(a.get_width(), a.get_height()); float3 c = 0;\n"
"  for (int i = 0; i < 4; i++) { float3 x = a.sample(s, q.uv + t * float2(i & 1 ? 1 : -1, i & 2 ? 1 : -1)).rgb; c += min(x, 8.); } c *= .25; float l = max(c.r, max(c.g, c.b)); return float4(c * smoothstep(.85, 2.2, l), 1); }\n"
"fragment float4 blur_f(Q q [[stage_in]], texture2d<float> a [[texture(0)]], constant float2 &d [[buffer(0)]]) { constexpr sampler s(filter::linear, address::clamp_to_edge); float3 c = 0; float w = 0; for (int i = -8; i <= 8; i++) { float g = exp(-i * i / 22.); c += a.sample(s, q.uv + d * i * 1.4).rgb * g; w += g; } return float4(c / w, 1); }\n"
"fragment float4 last_f(Q q [[stage_in]], texture2d<float> a [[texture(0)]], texture2d<float> b [[texture(1)]], constant Frame &u [[buffer(2)]]) { constexpr sampler s(filter::linear, address::clamp_to_edge);\n"
"  float3 c = a.sample(s, q.uv).rgb + b.sample(s, q.uv).rgb * .55; float2 p = q.uv - .5; c *= 1 - dot(p, p) * .62; c *= u.misc.y;\n"
"  c = saturate((c * (2.51 * c + .03)) / (c * (2.43 * c + .59) + .14)); c += (hash(float3(q.pos.xy, u.misc.x * 60.)) - .5) * .006; return float4(c, 1); }\n";

typedef struct { __strong id<MTLBuffer> v, i; NSUInteger n; } Mesh;
static struct {
    __strong id<MTLDevice> dev;
    __strong id<MTLCommandQueue> queue;
    __strong id<MTLRenderPipelineState> solid, clear, shade, back, pick, blur, last;
    __strong id<MTLDepthStencilState> depth, look;
    __strong id<MTLTexture> map, color, zed, flat, small[2], out[OUTS], none;
    Mesh mesh[MESHES];
    __strong id<MTLTexture> print[PRINTS];
    uint32_t w, h, turn, given;
    _Atomic int ready;
    _Atomic uint32_t age;
    _Atomic uint64_t gpu_ns;
    int state;
} S;

static id<MTLRenderPipelineState> recipe(id<MTLLibrary> lib, NSString *v, NSString *f, MTLPixelFormat c, bool z, bool blend, int samples) {
    MTLRenderPipelineDescriptor *d = [MTLRenderPipelineDescriptor new];
    d.vertexFunction = [lib newFunctionWithName:v];
    d.fragmentFunction = f ? [lib newFunctionWithName:f] : nil;
    d.colorAttachments[0].pixelFormat = c;
    if (z) d.depthAttachmentPixelFormat = MTLPixelFormatDepth32Float;
    d.rasterSampleCount = (NSUInteger)samples;
    if (blend) {
        d.colorAttachments[0].blendingEnabled = YES;
        d.colorAttachments[0].sourceRGBBlendFactor = MTLBlendFactorOne;
        d.colorAttachments[0].destinationRGBBlendFactor = MTLBlendFactorOneMinusSourceAlpha;
        d.colorAttachments[0].destinationAlphaBlendFactor = MTLBlendFactorOne;
    }
    NSError *e = nil;
    id<MTLRenderPipelineState> p = [S.dev newRenderPipelineStateWithDescriptor:d error:&e];
    if (!p) NSLog(@"scene: %@", e);
    return p;
}

static id<MTLTexture> sheet(MTLPixelFormat f, NSUInteger w, NSUInteger h, int samples, MTLStorageMode mode, MTLTextureUsage use) {
    MTLTextureDescriptor *d = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:f width:w height:h mipmapped:NO];
    if (samples > 1) { d.textureType = MTLTextureType2DMultisample; d.sampleCount = (NSUInteger)samples; }
    d.storageMode = mode;
    d.usage = use;
    return [S.dev newTextureWithDescriptor:d];
}

/* Compiles once. 0 when this computer can draw it. */
int32_t bdawn_scene_open(void) {
    if (S.state) return S.state == 1 ? 0 : -1;
    S.state = 2;
    @autoreleasepool {
        S.dev = MTLCreateSystemDefaultDevice();
        if (!S.dev) return -1;
        NSError *e = nil;
        id<MTLLibrary> lib = [S.dev newLibraryWithSource:CODE options:nil error:&e];
        if (!lib) { NSLog(@"scene: %@", e); return -1; }
        S.queue = [S.dev newCommandQueue];
        MTLPixelFormat hdr = MTLPixelFormatRGBA16Float;
        S.solid = recipe(lib, @"solid_v", @"solid_f", hdr, true, false, SAMPLES);
        S.clear = recipe(lib, @"solid_v", @"solid_f", hdr, true, true, SAMPLES);
        S.back = recipe(lib, @"full_v", @"back_f", hdr, true, false, SAMPLES);
        S.shade = recipe(lib, @"shade_v", nil, MTLPixelFormatInvalid, true, false, 1);
        S.pick = recipe(lib, @"full_v", @"pick_f", hdr, false, false, 1);
        S.blur = recipe(lib, @"full_v", @"blur_f", hdr, false, false, 1);
        S.last = recipe(lib, @"full_v", @"last_f", MTLPixelFormatBGRA8Unorm_sRGB, false, false, 1);
        MTLDepthStencilDescriptor *d = [MTLDepthStencilDescriptor new];
        d.depthCompareFunction = MTLCompareFunctionLess;
        d.depthWriteEnabled = YES;
        S.depth = [S.dev newDepthStencilStateWithDescriptor:d];
        d.depthWriteEnabled = NO;
        S.look = [S.dev newDepthStencilStateWithDescriptor:d];
        S.map = sheet(MTLPixelFormatDepth32Float, SHADOW, SHADOW / 2 + SHADOW / 4, 1, MTLStorageModePrivate, MTLTextureUsageRenderTarget | MTLTextureUsageShaderRead);
        S.none = sheet(MTLPixelFormatRGBA8Unorm, 1, 1, 1, MTLStorageModeManaged, MTLTextureUsageShaderRead);
        if (!S.solid || !S.clear || !S.back || !S.shade || !S.pick || !S.blur || !S.last || !S.map || !S.none) return -1;
        atomic_store(&S.ready, -1);
        S.given = OUTS;
    }
    S.state = 1;
    return 0;
}

/* Eight numbers a point: place, normal and place on its print. */
int32_t bdawn_scene_mesh(uint32_t id, const float *v, size_t vn, const uint32_t *ix, size_t n) {
    if (S.state != 1 || id >= MESHES || vn < 24 || n < 3) return -1;
    for (size_t k = 0; k < n; k++) if ((size_t)ix[k] * 8 + 8 > vn) return -1;
    @autoreleasepool {
        S.mesh[id].v = [S.dev newBufferWithBytes:v length:vn * 4 options:MTLResourceStorageModeShared];
        S.mesh[id].i = [S.dev newBufferWithBytes:ix length:n * 4 options:MTLResourceStorageModeShared];
        S.mesh[id].n = n;
    }
    return 0;
}

static CGColorRef ink_of(uint32_t c, CGColorSpaceRef sp) {
    CGFloat p[4] = {((c >> 24) & 255) / 255.0, ((c >> 16) & 255) / 255.0, ((c >> 8) & 255) / 255.0, (c & 255) / 255.0};
    return CGColorCreate(sp, p);
}

/* What is printed on a surface, one order per line and fields apart by `|`:
 *   T|x|y|size|weight|RRGGBBAA|align|spacing|words    L|x1|y1|x2|y2|width|color
 *   A|x|y|radius|from|to|width|color                  R|x|y|w|h|corner|color */
int32_t bdawn_scene_print(uint32_t place, uint32_t w, uint32_t h, const char *orders, size_t len) {
    if (S.state != 1 || place == 0 || place >= PRINTS || !w || !h || w > 8192 || h > 8192) return -1;
    @autoreleasepool {
        NSString *all = [[NSString alloc] initWithBytes:orders length:len encoding:NSUTF8StringEncoding];
        CGColorSpaceRef sp = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
        CGContextRef c = CGBitmapContextCreate(NULL, w, h, 8, (size_t)w * 4, sp, (CGBitmapInfo)kCGImageAlphaPremultipliedLast);
        if (!c || !all) { CGColorSpaceRelease(sp); if (c) CGContextRelease(c); return -1; }
        CGContextTranslateCTM(c, 0, h);
        CGContextScaleCTM(c, 1, -1);
        CGContextSetTextMatrix(c, CGAffineTransformMakeScale(1, -1));
        CGContextSetLineCap(c, kCGLineCapButt);
        for (NSString *line in [all componentsSeparatedByString:@"\n"]) {
            NSArray<NSString *> *f = [line componentsSeparatedByString:@"|"];
            if (f.count < 7) continue;
            double q[7] = {0};
            for (NSUInteger k = 1; k < 7; k++) q[k] = f[k].doubleValue;
            unichar what = [f[0] length] ? [f[0] characterAtIndex:0] : 0;
            NSString *hex = what == 'T' ? f[5] : what == 'A' ? (f.count > 7 ? f[7] : @"0") : f[6];
            unsigned v = 0;
            [[NSScanner scannerWithString:hex] scanHexInt:&v];
            CGColorRef ink = ink_of(v, sp);
            CGContextSetStrokeColorWithColor(c, ink);
            CGContextSetFillColorWithColor(c, ink);
            if (what == 'T' && f.count > 8) {
                NSString *face = q[4] < 1 ? @"AvenirNext-Medium" : q[4] < 2 ? @"AvenirNext-DemiBold" : @"AvenirNextCondensed-DemiBold";
                NSFont *font = [NSFont fontWithName:face size:q[3]] ?: [NSFont systemFontOfSize:q[3] weight:NSFontWeightMedium];
                NSString *colour = (__bridge NSString *)kCTForegroundColorAttributeName;
                NSDictionary *how = @{NSFontAttributeName : font, NSKernAttributeName : @([f[7] doubleValue]), colour : (__bridge id)ink};
                NSAttributedString *t = [[NSAttributedString alloc] initWithString:f[8] attributes:how];
                CTLineRef l = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)t);
                double wide = CTLineGetTypographicBounds(l, NULL, NULL, NULL) - f[7].doubleValue;
                CGContextSetTextPosition(c, q[1] - wide * q[6], q[2] + font.capHeight * 0.5);
                CTLineDraw(l, c);
                CFRelease(l);
            } else if (what == 'L') {
                CGContextSetLineWidth(c, q[5]);
                CGContextMoveToPoint(c, q[1], q[2]);
                CGContextAddLineToPoint(c, q[3], q[4]);
                CGContextStrokePath(c);
            } else if (what == 'A') {
                CGContextSetLineWidth(c, q[6]);
                CGContextAddArc(c, q[1], q[2], q[3], q[4], q[5], 0);
                CGContextStrokePath(c);
            } else if (what == 'R') {
                CGPathRef p = CGPathCreateWithRoundedRect(CGRectMake(q[1], q[2], q[3], q[4]), MIN(q[5], q[3] / 2), MIN(q[5], q[4] / 2), NULL);
                CGContextAddPath(c, p);
                CGContextFillPath(c);
                CGPathRelease(p);
            }
            CGColorRelease(ink);
        }
        MTLTextureDescriptor *d = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm_sRGB width:w height:h mipmapped:YES];
        d.storageMode = MTLStorageModeManaged;
        d.usage = MTLTextureUsageShaderRead;
        id<MTLTexture> t = [S.dev newTextureWithDescriptor:d];
        [t replaceRegion:MTLRegionMake2D(0, 0, w, h) mipmapLevel:0 withBytes:CGBitmapContextGetData(c) bytesPerRow:(NSUInteger)w * 4];
        id<MTLCommandBuffer> b = [S.queue commandBuffer];
        id<MTLBlitCommandEncoder> e = [b blitCommandEncoder];
        [e generateMipmapsForTexture:t];
        [e endEncoding];
        [b commit];
        S.print[place] = t;
        CGContextRelease(c);
        CGColorSpaceRelease(sp);
    }
    return 0;
}

static bool sized(uint32_t w, uint32_t h) {
    if (S.w == w && S.h == h && S.color) return true;
    MTLTextureUsage rt = MTLTextureUsageRenderTarget, both = rt | MTLTextureUsageShaderRead;
    MTLStorageMode less = S.dev.hasUnifiedMemory ? MTLStorageModeMemoryless : MTLStorageModePrivate;
    S.color = sheet(MTLPixelFormatRGBA16Float, w, h, SAMPLES, less, rt);
    S.zed = sheet(MTLPixelFormatDepth32Float, w, h, SAMPLES, less, rt);
    S.flat = sheet(MTLPixelFormatRGBA16Float, w, h, 1, MTLStorageModePrivate, both);
    for (int k = 0; k < 2; k++) S.small[k] = sheet(MTLPixelFormatRGBA16Float, MAX(1u, w / 4), MAX(1u, h / 4), 1, MTLStorageModePrivate, both);
    bool ok = S.color && S.zed && S.flat && S.small[0] && S.small[1];
    /* What was given out stays alive with whoever shows it. */
    for (int k = 0; k < OUTS; k++) { S.out[k] = sheet(MTLPixelFormatBGRA8Unorm_sRGB, w, h, 1, MTLStorageModePrivate, both); ok = ok && S.out[k]; }
    atomic_fetch_add(&S.age, 1);
    atomic_store(&S.ready, -1);
    S.w = ok ? w : 0;
    S.h = h;
    return ok;
}

static void flat_pass(id<MTLCommandBuffer> b, id<MTLRenderPipelineState> p, id<MTLTexture> to, id<MTLTexture> a, id<MTLTexture> c, const float *frame, const float *step) {
    MTLRenderPassDescriptor *d = [MTLRenderPassDescriptor renderPassDescriptor];
    d.colorAttachments[0].texture = to;
    d.colorAttachments[0].loadAction = MTLLoadActionDontCare;
    d.colorAttachments[0].storeAction = MTLStoreActionStore;
    id<MTLRenderCommandEncoder> e = [b renderCommandEncoderWithDescriptor:d];
    [e setRenderPipelineState:p];
    [e setFragmentTexture:a atIndex:0];
    if (c) [e setFragmentTexture:c atIndex:1];
    if (step) [e setFragmentBytes:step length:8 atIndex:0];
    [e setFragmentBytes:frame length:FRAME * 4 atIndex:2];
    [e drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
    [e endEncoding];
}

/* Asks the card for one picture and gives the last one that is finished, as the address of its
 * texture, or 0. `wait` finishes this one first, for the first picture and for files. */
uint64_t bdawn_scene_draw(uint32_t w, uint32_t h, const float *frame, size_t fn, const float *items, size_t n, uint32_t wait) {
    if (S.state != 1 || w < 8 || h < 8 || w > 8192 || h > 8192 || fn != FRAME || n % ITEM) return 0;
    @autoreleasepool {
        if (!sized(w, h)) return 0;
        /* Never over the picture on screen nor the one before it, which may still be in use. */
        uint32_t k = (S.turn + 1) % OUTS;
        int seen = atomic_load(&S.ready);
        while ((int)k == seen || k == S.given) k = (k + 1) % OUTS;
        S.turn = k;
        id<MTLCommandBuffer> b = [S.queue commandBuffer];
        MTLRenderPassDescriptor *d = [MTLRenderPassDescriptor renderPassDescriptor];
        d.depthAttachment.texture = S.map;
        d.depthAttachment.loadAction = MTLLoadActionClear;
        d.depthAttachment.storeAction = MTLStoreActionStore;
        d.depthAttachment.clearDepth = 1;
        id<MTLRenderCommandEncoder> e = [b renderCommandEncoderWithDescriptor:d];
        [e setRenderPipelineState:S.shade];
        [e setDepthStencilState:S.depth];
        [e setVertexBytes:frame length:FRAME * 4 atIndex:2];
        size_t count = n / ITEM;
        for (size_t j = 0; j < count; j++) {
            const float *m = items + j * ITEM;
            uint32_t id = (uint32_t)m[0], flags = (uint32_t)m[3];
            if (id >= MESHES || !S.mesh[id].n || flags) continue;
            [e setVertexBuffer:S.mesh[id].v offset:0 atIndex:1];
            [e setVertexBytes:m length:ITEM * 4 atIndex:3];
            [e drawIndexedPrimitives:MTLPrimitiveTypeTriangle indexCount:S.mesh[id].n indexType:MTLIndexTypeUInt32 indexBuffer:S.mesh[id].i indexBufferOffset:0];
        }
        [e endEncoding];
        d = [MTLRenderPassDescriptor renderPassDescriptor];
        d.colorAttachments[0].texture = S.color;
        d.colorAttachments[0].resolveTexture = S.flat;
        d.colorAttachments[0].loadAction = MTLLoadActionDontCare;
        d.colorAttachments[0].storeAction = MTLStoreActionMultisampleResolve;
        d.depthAttachment.texture = S.zed;
        d.depthAttachment.loadAction = MTLLoadActionClear;
        d.depthAttachment.storeAction = MTLStoreActionDontCare;
        d.depthAttachment.clearDepth = 1;
        e = [b renderCommandEncoderWithDescriptor:d];
        [e setFragmentBytes:frame length:FRAME * 4 atIndex:2];
        [e setVertexBytes:frame length:FRAME * 4 atIndex:2];
        [e setRenderPipelineState:S.back];
        [e setDepthStencilState:S.look];
        [e drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
        [e setFragmentTexture:S.map atIndex:0];
        for (int pass = 0; pass < 2; pass++) {
            [e setRenderPipelineState:pass ? S.clear : S.solid];
            [e setDepthStencilState:pass ? S.look : S.depth];
            for (size_t j = 0; j < count; j++) {
                const float *m = items + j * ITEM;
                uint32_t id = (uint32_t)m[0], t = (uint32_t)m[2], flags = (uint32_t)m[3];
                if (id >= MESHES || !S.mesh[id].n || (int)(flags & 1) != pass) continue;
                [e setFragmentTexture:t < PRINTS && S.print[t] ? S.print[t] : S.none atIndex:1];
                [e setVertexBuffer:S.mesh[id].v offset:0 atIndex:1];
                [e setVertexBuffer:S.mesh[id].v offset:0 atIndex:0];
                [e setVertexBytes:m length:ITEM * 4 atIndex:3];
                [e setFragmentBytes:m length:ITEM * 4 atIndex:3];
                [e drawIndexedPrimitives:MTLPrimitiveTypeTriangle indexCount:S.mesh[id].n indexType:MTLIndexTypeUInt32 indexBuffer:S.mesh[id].i indexBufferOffset:0];
            }
        }
        [e endEncoding];
        float across[2] = {4.0f / (float)w, 0}, down[2] = {0, 4.0f / (float)h};
        flat_pass(b, S.pick, S.small[0], S.flat, nil, frame, NULL);
        flat_pass(b, S.blur, S.small[1], S.small[0], nil, frame, across);
        flat_pass(b, S.blur, S.small[0], S.small[1], nil, frame, down);
        flat_pass(b, S.last, S.out[k], S.flat, S.small[0], frame, NULL);
        uint32_t age = atomic_load(&S.age);
        [b addCompletedHandler:^(id<MTLCommandBuffer> x) {
            atomic_store(&S.gpu_ns, (uint64_t)((x.GPUEndTime - x.GPUStartTime) * 1e9));
            /* One of another size finishing late does not count. */
            if (x.status == MTLCommandBufferStatusCompleted && atomic_load(&S.age) == age) atomic_store(&S.ready, (int)k);
        }];
        [b commit];
        if (wait) [b waitUntilCompleted];
        seen = atomic_load(&S.ready);
        if (seen < 0) return 0;
        S.given = (uint32_t)seen;
        return (uint64_t)(uintptr_t)(__bridge void *)S.out[seen];
    }
}
uint64_t bdawn_scene_ns(void) { return atomic_load(&S.gpu_ns); }

/* Writes the last finished picture as a PNG file, to look at it without a window. 0 when it is there. */
int32_t bdawn_scene_save(const char *path, size_t len) {
    int seen = atomic_load(&S.ready);
    if (S.state != 1 || seen < 0) return -1;
    @autoreleasepool {
        id<MTLTexture> t = S.out[seen];
        size_t row = t.width * 4;
        id<MTLBuffer> to = [S.dev newBufferWithLength:row * t.height options:MTLResourceStorageModeShared];
        id<MTLCommandBuffer> b = [S.queue commandBuffer];
        id<MTLBlitCommandEncoder> e = [b blitCommandEncoder];
        [e copyFromTexture:t sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0, 0, 0) sourceSize:MTLSizeMake(t.width, t.height, 1) toBuffer:to destinationOffset:0 destinationBytesPerRow:row destinationBytesPerImage:row * t.height];
        [e endEncoding];
        [b commit];
        [b waitUntilCompleted];
        CGColorSpaceRef sp = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
        CGContextRef c = CGBitmapContextCreate(to.contents, t.width, t.height, 8, row, sp, (CGBitmapInfo)kCGImageAlphaNoneSkipFirst | kCGBitmapByteOrder32Little);
        CGImageRef i = c ? CGBitmapContextCreateImage(c) : NULL;
        NSData *png = i ? [[[NSBitmapImageRep alloc] initWithCGImage:i] representationUsingType:NSBitmapImageFileTypePNG properties:@{}] : nil;
        NSString *p = [[NSString alloc] initWithBytes:path length:len encoding:NSUTF8StringEncoding];
        BOOL ok = png && p && [png writeToFile:p atomically:YES];
        if (i) CGImageRelease(i);
        if (c) CGContextRelease(c);
        CGColorSpaceRelease(sp);
        return ok ? 0 : -1;
    }
}
