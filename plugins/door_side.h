/* The plugin's side of the studio: `au_host door ID STATE TITLE` with the shared memory as file 3.
 * One thread works the sound; the main one keeps the window and the settings. */
#include "../app/native/door.h"
#include <mach/mach.h>
#include <mach/mach_time.h>
#include <mach/thread_policy.h>
#include <os/os_sync_wait_on_address.h>
#include <pthread.h>
#include <sys/mman.h>

/* Kind, unit and maker as text. Anything but letters and digits goes as %20. */
static NSString *plug_id(AudioComponentDescription d) {
    OSType c[3] = {d.componentType, d.componentSubType, d.componentManufacturer};
    NSMutableString *s = [NSMutableString new];
    for (int i = 0; i < 3; i++) {
        if (i) [s appendString:@"."];
        for (int k = 24; k >= 0; k -= 8) { unsigned char b = (c[i] >> k) & 255; if (b < 128 && isalnum(b)) [s appendFormat:@"%c", b]; else [s appendFormat:@"%%%02X", b]; }
    }
    return s;
}
static BOOL plug_read(const char *s, AudioComponentDescription *d) {
    OSType c[3] = {0};
    for (int i = 0; i < 3; i++) {
        if (i && *s++ != '.') return NO;
        for (int k = 0; k < 4; k++) {
            unsigned b = 0;
            if (*s == '%') { if (!isxdigit((unsigned char)s[1]) || !isxdigit((unsigned char)s[2]) || sscanf(s + 1, "%2x", &b) != 1) return NO; s += 3; }
            else if (isalnum((unsigned char)*s)) b = (unsigned char)*s++;
            else return NO;
            c[i] = c[i] << 8 | b;
        }
    }
    *d = (AudioComponentDescription){c[0], c[1], c[2], 0, 0};
    return *s == 0 && (c[0] == 'aufx' || c[0] == 'aumf');
}
static int list_plugins(void) {
    for (AVAudioUnitComponent *c in [AVAudioUnitComponentManager.sharedAudioUnitComponentManager componentsMatchingPredicate:[NSPredicate predicateWithValue:YES]]) {
        AudioComponentDescription d = c.audioComponentDescription;
        if (d.componentType != 'aufx' && d.componentType != 'aumf') continue;
        NSString *clean[3] = {c.name ?: @"", c.manufacturerName ?: @"", c.versionString ?: @""};
        for (int i = 0; i < 3; i++) clean[i] = [[clean[i] componentsSeparatedByCharactersInSet:NSCharacterSet.controlCharacterSet] componentsJoinedByString:@" "];
        printf("%s\t%s\t%s\t%s\n", plug_id(d).UTF8String, clean[0].UTF8String, clean[1].UTF8String, clean[2].UTF8String);
    }
    return 0;
}

/* A plugin that misbehaves on request, for tests. It exists only when BDAW_PLUG_TEST names a file; the
 * file says `gain 0.5`, `latency 960`, `nan`, `hang` or `crash`. It delays the sound by its latency. */
@interface TestUnit : AUAudioUnit
@end
static _Atomic int t_mode;
static _Atomic uint32_t t_late;
static AUParameter *t_gain;
@implementation TestUnit { AUAudioUnitBusArray *_i, *_o; AUParameterTree *_t; }
- (instancetype)initWithComponentDescription:(AudioComponentDescription)d options:(AudioComponentInstantiationOptions)o error:(NSError **)e {
    if (!(self = [super initWithComponentDescription:d options:o error:e])) return nil;
    AVAudioFormat *f = [[AVAudioFormat alloc] initStandardFormatWithSampleRate:48000 channels:2];
    _i = [[AUAudioUnitBusArray alloc] initWithAudioUnit:self busType:AUAudioUnitBusTypeInput busses:@[[[AUAudioUnitBus alloc] initWithFormat:f error:e]]];
    _o = [[AUAudioUnitBusArray alloc] initWithAudioUnit:self busType:AUAudioUnitBusTypeOutput busses:@[[[AUAudioUnitBus alloc] initWithFormat:f error:e]]];
    t_gain = [AUParameterTree createParameterWithIdentifier:@"gain" name:@"Gain" address:0 min:0 max:2 unit:kAudioUnitParameterUnit_LinearGain unitName:nil flags:kAudioUnitParameterFlag_IsWritable | kAudioUnitParameterFlag_IsReadable valueStrings:nil dependentParameters:nil];
    _t = [AUParameterTree createTreeWithChildren:@[t_gain]];
    static _Atomic float g = 1;
    _t.implementorValueObserver = ^(AUParameter *p, AUValue v) { (void)p; atomic_store(&g, v); };
    _t.implementorValueProvider = ^AUValue(AUParameter *p) { (void)p; return atomic_load(&g); };
    self.maximumFramesToRender = DOOR_BLOCK;
    return self;
}
- (AUAudioUnitBusArray *)inputBusses { return _i; }
- (AUAudioUnitBusArray *)outputBusses { return _o; }
- (AUParameterTree *)parameterTree { return _t; }
- (NSTimeInterval)latency { return atomic_load(&t_late) / 48000.0; }
- (AUInternalRenderBlock)internalRenderBlock {
    AUParameter *gain = t_gain;
    static float line[2][65536]; static uint64_t at;
    return ^AUAudioUnitStatus(AudioUnitRenderActionFlags *fl, const AudioTimeStamp *t, AUAudioFrameCount n, NSInteger bus, AudioBufferList *b, const AURenderEvent *ev, AURenderPullInputBlock pull) {
        (void)fl; (void)bus; (void)ev;
        AudioUnitRenderActionFlags f2 = 0;
        AUAudioUnitStatus e = pull(&f2, t, n, 0, b);
        if (e) return e;
        int m = atomic_load(&t_mode);
        if (m == 3) abort();
        while (m == 2) usleep(1000);
        float g = gain.value; uint32_t late = atomic_load(&t_late);
        for (UInt32 c = 0; c < b->mNumberBuffers && c < 2; c++) {
            float *x = b->mBuffers[c].mData;
            for (uint32_t i = 0; i < n; i++) { line[c][(at + i) & 65535] = x[i]; x[i] = m == 1 ? NAN : g * line[c][(at + i - late) & 65535]; }
        }
        at += n;
        return noErr;
    };
}
@end
static void test_orders(void) {
    const char *path = getenv("BDAW_PLUG_TEST");
    NSString *s = path ? [NSString stringWithContentsOfFile:@(path) encoding:NSUTF8StringEncoding error:nil] : nil;
    static NSString *last;
    if (!s || [s isEqual:last]) return;
    last = s;
    int mode = 0;
    for (NSString *l in [s componentsSeparatedByString:@"\n"]) {
        if ([l hasPrefix:@"gain "]) t_gain.value = [l substringFromIndex:5].floatValue;
        if ([l hasPrefix:@"latency "]) atomic_store(&t_late, (uint32_t)[l substringFromIndex:8].intValue);
        if ([l isEqual:@"nan"]) mode = 1;
        if ([l isEqual:@"hang"]) mode = 2;
        if ([l isEqual:@"crash"]) mode = 3;
    }
    atomic_store(&t_mode, mode);
}

static Door *D;
static AUAudioUnit *Au;
static AURenderBlock Render;
static _Atomic int Over;

static void *work(void *ctx) {
    (void)ctx;
    pthread_setname_np("plugin");
    if (!D->offline) {
        /* The same class of thread that audio devices use: it needs little, often and soon. */
        mach_timebase_info_data_t tb; mach_timebase_info(&tb);
        double ms = 1e6 * tb.denom / tb.numer;
        thread_time_constraint_policy_data_t p = {(uint32_t)(2.9 * ms), (uint32_t)(1.0 * ms), (uint32_t)(2.6 * ms), 1};
        thread_policy_set(pthread_mach_thread_np(pthread_self()), THREAD_TIME_CONSTRAINT_POLICY, (thread_policy_t)&p, THREAD_TIME_CONSTRAINT_POLICY_COUNT);
    }
    uint64_t done = 0;
    __block uint64_t from = 0;
    AURenderPullInputBlock pull = ^AUAudioUnitStatus(AudioUnitRenderActionFlags *fl, const AudioTimeStamp *t, AUAudioFrameCount n, NSInteger bus, AudioBufferList *b) {
        (void)fl; (void)t;
        for (UInt32 c = 0; c < b->mNumberBuffers; c++) {
            float *y = b->mBuffers[c].mData;
            for (UInt32 i = 0; i < n; i++) y[i] = bus == 0 && c < 2 ? D->in[c][(from + i) & (DOOR_RING - 1)] : 0;
        }
        return noErr;
    };
    static float out[2][DOOR_BLOCK];
    struct { AudioBufferList l; AudioBuffer more; } bl;
    while (!atomic_load(&Over)) {
        uint64_t w = atomic_load_explicit(&D->in_w, memory_order_acquire);
        if (w == done) {
            if (__builtin_available(macOS 14.4, *)) os_sync_wait_on_address_with_timeout(&D->in_w, w, 8, OS_SYNC_WAIT_ON_ADDRESS_SHARED, OS_CLOCK_MACH_ABSOLUTE_TIME, 50000000);
            else usleep(D->offline ? 50 : 300);
            continue;
        }
        /* Too far behind: what waited is worth nothing, so it goes on from now. */
        if (w - done > DOOR_RING / 2) { done = w - 64; atomic_store(&D->bad, w + atomic_load(&D->latency)); }
        uint32_t n = w - done > DOOR_BLOCK ? DOOR_BLOCK : (uint32_t)(w - done);
        from = done;
        bl.l.mNumberBuffers = 2;
        for (int c = 0; c < 2; c++) bl.l.mBuffers[c] = (AudioBuffer){1, n * 4, out[c]};
        AudioTimeStamp ts = {.mSampleTime = (double)done, .mHostTime = mach_absolute_time(), .mFlags = kAudioTimeStampSampleTimeValid | kAudioTimeStampHostTimeValid};
        AudioUnitRenderActionFlags fl = 0;
        OSStatus e = Render(&fl, &ts, n, 0, &bl.l, pull);
        float odd = 0;
        for (int c = 0; c < 2; c++) {
            const float *x = bl.l.mBuffers[c].mData;
            for (uint32_t i = 0; i < n; i++) { float v = e ? NAN : x[i]; odd += v - v; D->out[c][(done + i) & (DOOR_RING - 1)] = v; }
        }
        done += n;
        if (odd != 0) {
            /* Numbers that are not numbers stay inside a filter for ever, so it starts clean. */
            for (int c = 0; c < 2; c++) for (uint32_t i = 0; i < n; i++) D->out[c][(done - n + i) & (DOOR_RING - 1)] = 0;
            atomic_store(&D->bad, done + atomic_load(&D->latency));
            atomic_fetch_add(&D->broken, 1);
            [Au reset];
        }
        atomic_store_explicit(&D->out_w, done, memory_order_release);
    }
    return NULL;
}

@interface Side : NSObject <NSWindowDelegate>
@end
@implementation Side {
    NSString *_file, *_title; NSData *_last; NSWindow *_w; NSViewController *_vc; uint32_t _shown, _asked; int _round; BOOL _busy; pthread_t _th;
}
- (instancetype)initWithFile:(NSString *)f title:(NSString *)t { self = [super init]; _file = f; _title = t; return self; }
- (void)fail:(NSString *)why { strlcpy(D->error, why.UTF8String ?: "", sizeof D->error); atomic_store(&D->status, DOOR_FAILED); exit(1); }
- (void)open:(AudioComponentDescription)d {
    [AUAudioUnit instantiateWithComponentDescription:d options:0 completionHandler:^(AUAudioUnit *u, NSError *e) {
        dispatch_async(dispatch_get_main_queue(), ^{ if (u) [self ready:u]; else [self fail:e.localizedDescription ?: @"no cargó"]; }); }];
}
- (void)ready:(AUAudioUnit *)u {
    Au = u;
    NSError *e = nil;
    AVAudioFormat *f = [[AVAudioFormat alloc] initStandardFormatWithSampleRate:D->rate channels:2];
    if (!u.inputBusses.count || !u.outputBusses.count) [self fail:@"no recibe sonido"];
    if (![u.inputBusses[0] setFormat:f error:&e] || ![u.outputBusses[0] setFormat:f error:&e]) [self fail:@"no acepta estéreo a esta frecuencia"];
    u.inputBusses[0].enabled = YES; u.outputBusses[0].enabled = YES;
    u.maximumFramesToRender = DOOR_BLOCK;
    u.renderingOffline = D->offline != 0;
    u.contextName = _title;
    u.musicalContextBlock = ^BOOL(double *tempo, double *num, NSInteger *den, double *beat, NSInteger *next, double *bar) {
        double b = atomic_load(&D->beat) / 65536.0;
        if (b <= 0) return NO;
        double p = (double)atomic_load(&D->pos) / b;
        if (tempo) *tempo = 60.0 * D->rate / b;
        if (num) *num = 4;
        if (den) *den = 4;
        if (beat) *beat = p;
        if (next) *next = (NSInteger)((ceil(p) - p) * b);
        if (bar) *bar = floor(p / 4) * 4;
        return YES;
    };
    u.transportStateBlock = ^BOOL(AUHostTransportStateFlags *fl, double *at, double *from, double *to) {
        if (fl) *fl = atomic_load(&D->playing) ? AUHostTransportStateMoving : 0;
        if (at) *at = (double)atomic_load(&D->pos);
        if (from) *from = 0;
        if (to) *to = 0;
        return YES;
    };
    NSData *was = [NSData dataWithContentsOfFile:_file];
    NSDictionary *st = was ? [NSPropertyListSerialization propertyListWithData:was options:0 format:NULL error:nil] : nil;
    if ([st isKindOfClass:NSDictionary.class]) { @try { u.fullState = st; } @catch (NSException *x) { (void)x; } _last = was; }
    if (![u allocateRenderResourcesAndReturnError:&e]) [self fail:e.localizedDescription ?: @"no arrancó"];
    Render = u.renderBlock;
    [self late];
    pthread_attr_t a; pthread_attr_init(&a); pthread_attr_setstacksize(&a, 4 << 20);
    pthread_create(&_th, &a, work, NULL);
    atomic_store_explicit(&D->status, DOOR_READY, memory_order_release);
    [NSTimer scheduledTimerWithTimeInterval:0.05 target:self selector:@selector(tick) userInfo:nil repeats:YES];
    [NSWorkspace.sharedWorkspace.notificationCenter addObserver:self selector:@selector(front:) name:NSWorkspaceDidActivateApplicationNotification object:nil];
}
- (void)late { test_orders(); double s = Au.latency * D->rate; atomic_store(&D->latency, s > 0 && s < 1e6 ? (uint32_t)lround(s) : 0); }
/* Its settings, through a file aside, only when they changed. */
- (void)save {
    if (D->offline) return;
    NSDictionary *st = Au.fullState;
    NSData *x = st ? [NSPropertyListSerialization dataWithPropertyList:st format:NSPropertyListBinaryFormat_v1_0 options:0 error:nil] : nil;
    if (!x || [x isEqual:_last]) return;
    [NSFileManager.defaultManager createDirectoryAtPath:_file.stringByDeletingLastPathComponent withIntermediateDirectories:YES attributes:nil error:nil];
    if ([x writeToFile:_file options:NSDataWritingAtomic error:nil]) _last = x;
}
- (void)tick {
    if (atomic_load(&D->quit) || getppid() == 1) {
        [self save];
        atomic_store(&Over, 1);
        pthread_join(_th, NULL);
        exit(0);
    }
    if (++_round % 4 == 0) [self late];
    uint32_t a = atomic_load(&D->save);
    if (a != _asked) { _asked = a; [self save]; atomic_store(&D->saved, a); }
    else if (_round % 40 == 0 && _w.visible) [self save];
    if (_shown != atomic_load(&D->show)) { _shown = atomic_load(&D->show); [self show]; }
}
- (void)show {
    if (_w) { [self raise]; return; }
    if (_busy) return;
    _busy = YES;
    [Au requestViewControllerWithCompletionHandler:^(AUViewControllerBase *v) { dispatch_async(dispatch_get_main_queue(), ^{
        self->_busy = NO;
        NSViewController *vc = v;
        if (!vc) { if (@available(macOS 13.0, *)) { AUGenericViewController *g = [AUGenericViewController new]; g.auAudioUnit = Au; g.preferredContentSize = NSMakeSize(460, 420); vc = g; } }
        if (!vc) return;
        self->_vc = vc;
        NSSize z = vc.view.fittingSize;
        if (z.width < 50 || z.height < 50) z = vc.view.frame.size;
        if (vc.preferredContentSize.width > 50) z = vc.preferredContentSize;
        self->_w = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, MAX(z.width, 200), MAX(z.height, 100))
            styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskResizable backing:NSBackingStoreBuffered defer:NO];
        self->_w.releasedWhenClosed = NO;
        self->_w.delegate = self;
        self->_w.title = [NSString stringWithFormat:@"%@ · %@", Au.audioUnitName ?: @"Plugin", self->_title];
        self->_w.contentViewController = vc;
        [self->_w center];
        [self raise];
    }); }];
}
- (void)raise { _w.level = NSFloatingWindowLevel; [_w makeKeyAndOrderFront:nil]; [NSApp activateIgnoringOtherApps:YES]; atomic_store(&D->window, 1); }
/* Above the studio while somebody works in it, and like any other window when another program is in front. */
- (void)front:(NSNotification *)n {
    pid_t p = [n.userInfo[NSWorkspaceApplicationKey] processIdentifier];
    _w.level = p == getppid() || p == getpid() ? NSFloatingWindowLevel : NSNormalWindowLevel;
}
- (BOOL)windowShouldClose:(NSWindow *)w { [w orderOut:nil]; [self save]; atomic_store(&D->window, 0); return NO; }
@end

static int run_door(const char *plug, const char *file, const char *title) {
    AudioComponentDescription d;
    D = mmap(NULL, sizeof(Door), PROT_READ | PROT_WRITE, MAP_SHARED, 3, 0);
    if (D == MAP_FAILED || D->magic != DOOR_MAGIC) return 2;
    mlock(D, sizeof(Door));
    [NSApplication sharedApplication];
    [NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory];
    Side *s = [[Side alloc] initWithFile:@(file) title:@(title)];
    if (!plug_read(plug, &d)) [s fail:@"nombre no válido"];
    if (getenv("BDAW_PLUG_TEST")) {
        AudioComponentDescription t = {'aufx', 'prub', 'Blda', 0, 0};
        [AUAudioUnit registerSubclass:TestUnit.class asComponentDescription:t name:@"Blood: Prueba" version:1];
    }
    /* Not installed here is said as it is, without waiting for the system to look for it. */
    if (!AudioComponentFindNext(NULL, &d)) [s fail:@"no está instalado en esta computadora"];
    [s open:d];
    [NSApp run];
    return 0;
}
