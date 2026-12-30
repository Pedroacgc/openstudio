/* One Audio Unit in its own process, so a plugin that crashes cannot take the studio with it.
 *   au_host list
 *   au_host test TYPE SUBTYPE MAKER [EDITOR.png] [--show SECONDS]
 * `test` loads the plugin, processes one second of a 440 Hz tone offline, saves and restores its state,
 * opens its own editor and reports JSON, one fact per line. The studio uses `plugins` and `door`: see door_side.h. */
#import <AVFoundation/AVFoundation.h>
#import <AudioToolbox/AudioToolbox.h>
#import <Cocoa/Cocoa.h>
#import <CoreAudioKit/CoreAudioKit.h>

static void say(NSString *what, id value) {
    NSData *j = [NSJSONSerialization dataWithJSONObject:@{what: value} options:NSJSONWritingWithoutEscapingSlashes error:nil];
    printf("%.*s\n", (int)j.length, (const char *)j.bytes); fflush(stdout);
}
static OSType code(const char *s) { return (OSType)s[0] << 24 | (OSType)s[1] << 16 | (OSType)s[2] << 8 | (OSType)s[3]; }
static NSString *text(OSType c) { char s[5] = {c >> 24, c >> 16, c >> 8, c, 0}; return [NSString stringWithCString:s encoding:NSMacOSRomanStringEncoding]; }
static BOOL wait_for(BOOL *done, double seconds) {
    NSDate *end = [NSDate dateWithTimeIntervalSinceNow:seconds];
    while (!*done && end.timeIntervalSinceNow > 0)
        [NSRunLoop.mainRunLoop runMode:NSDefaultRunLoopMode beforeDate:[NSDate dateWithTimeIntervalSinceNow:0.01]];
    return *done;
}

#include "door_side.h"

int main(int argc, const char **argv) { @autoreleasepool {
    if (argc > 1 && !strcmp(argv[1], "list")) {
        for (AVAudioUnitComponent *c in [AVAudioUnitComponentManager.sharedAudioUnitComponentManager componentsMatchingPredicate:[NSPredicate predicateWithValue:YES]]) {
            AudioComponentDescription d = c.audioComponentDescription;
            if (d.componentType == 'aufx' || d.componentType == 'aumu' || d.componentType == 'aumf')
                printf("%s %s %s  %s\n", text(d.componentType).UTF8String, text(d.componentSubType).UTF8String, text(d.componentManufacturer).UTF8String, c.name.UTF8String);
        }
        return 0;
    }
    if (argc > 1 && !strcmp(argv[1], "plugins")) return list_plugins();
    if (argc == 5 && !strcmp(argv[1], "door")) return run_door(argv[2], argv[3], argv[4]);
    if (argc < 5 || strcmp(argv[1], "test") || strlen(argv[2]) != 4 || strlen(argv[3]) != 4 || strlen(argv[4]) != 4) { fprintf(stderr, "au_host list | test TYPE SUBTYPE MAKER [PNG] [--show S]\n"); return 2; }
    [NSApplication sharedApplication];
    double show = 0; const char *png = NULL;
    for (int i = 5; i < argc; i++) if (!strcmp(argv[i], "--show") && i + 1 < argc) show = atof(argv[++i]); else png = argv[i];
    [NSApp setActivationPolicy:show > 0 ? NSApplicationActivationPolicyRegular : NSApplicationActivationPolicyAccessory];

    AudioComponentDescription d = {code(argv[2]), code(argv[3]), code(argv[4]), 0, 0};
    __block AUAudioUnit *au = nil; __block NSError *err = nil; __block BOOL done = NO;
    [AUAudioUnit instantiateWithComponentDescription:d options:0 completionHandler:^(AUAudioUnit *u, NSError *e) {
        dispatch_async(dispatch_get_main_queue(), ^{ au = u; err = e; done = YES; }); }];
    if (!wait_for(&done, 20) || !au) { say(@"error", err.localizedDescription ?: @"no cargó"); return 1; }
    say(@"plugin", au.audioUnitName ?: @"?");

    AVAudioFormat *f = [[AVAudioFormat alloc] initStandardFormatWithSampleRate:48000 channels:2];
    if (au.inputBusses.count) { [au.inputBusses[0] setFormat:f error:&err]; au.inputBusses[0].enabled = YES; }
    [au.outputBusses[0] setFormat:f error:&err]; au.outputBusses[0].enabled = YES;
    au.maximumFramesToRender = 512;
    if (![au allocateRenderResourcesAndReturnError:&err]) { say(@"error", err.localizedDescription ?: @"sin recursos"); return 1; }
    say(@"latency_frames", @(au.latency * 48000)); say(@"parameters", @(au.parameterTree.allParameters.count));
    AURenderBlock render = au.renderBlock;
    AVAudioPCMBuffer *out = [[AVAudioPCMBuffer alloc] initWithPCMFormat:f frameCapacity:512];
    __block double phase = 0;
    AURenderPullInputBlock pull = ^AUAudioUnitStatus(AudioUnitRenderActionFlags *fl, const AudioTimeStamp *t, AUAudioFrameCount n, NSInteger bus, AudioBufferList *b) {
        double p = phase;
        for (UInt32 i = 0; i < n; i++, p += 2 * M_PI * 440 / 48000) for (UInt32 c = 0; c < b->mNumberBuffers; c++) ((float *)b->mBuffers[c].mData)[i] = 0.25f * (float)sin(p);
        phase = p; return noErr; };
    double sum = 0; float top = 0; int bad = 0; uint64_t worst = 0;
    for (int k = 0; k < 94; k++) {
        out.frameLength = 512;
        AudioTimeStamp ts = {.mSampleTime = k * 512.0, .mFlags = kAudioTimeStampSampleTimeValid}; AudioUnitRenderActionFlags fl = 0;
        uint64_t t0 = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
        OSStatus r = render(&fl, &ts, 512, 0, out.mutableAudioBufferList, pull);
        uint64_t dt = clock_gettime_nsec_np(CLOCK_UPTIME_RAW) - t0; if (k && dt > worst) worst = dt;
        if (r) { say(@"error", @(r)); return 1; }
        for (int i = 0; i < 512; i++) { float x = out.floatChannelData[0][i]; if (!isfinite(x)) bad++; else { sum += x * x; top = fmaxf(top, fabsf(x)); } }
    }
    say(@"processed", @{@"seconds": @(94 * 512 / 48000.0), @"rms": @(sqrt(sum / (94 * 512))), @"peak": @(top), @"not_finite": @(bad), @"worst_block_us": @(worst / 1000)});

    NSDictionary *state = au.fullState; BOOL same = NO;
    AUParameter *p = nil; for (AUParameter *q in au.parameterTree.allParameters) if ((q.flags & kAudioUnitParameterFlag_IsWritable) && q.maxValue > q.minValue) { p = q; break; }
    if (p && state) {
        float was = p.value, other = was > (p.minValue + p.maxValue) / 2 ? p.minValue : p.maxValue;
        p.value = other; BOOL moved = fabsf(p.value - was) > 1e-6f; au.fullState = state; done = NO; wait_for(&done, 0.3);
        same = moved && fabsf([au.parameterTree parameterWithAddress:p.address].value - was) <= 1e-3f * (p.maxValue - p.minValue);
    }
    say(@"state_restored", p ? @(same) : (id)@"sin parámetros"); say(@"state_bytes", @([NSPropertyListSerialization dataWithPropertyList:state ?: @{} format:NSPropertyListBinaryFormat_v1_0 options:0 error:nil].length));

    __block NSViewController *vc = nil; done = NO;
    [au requestViewControllerWithCompletionHandler:^(AUViewControllerBase *v) { dispatch_async(dispatch_get_main_queue(), ^{ vc = v; done = YES; }); }];
    wait_for(&done, 10);
    if (!vc) { say(@"editor", @"no ofrece editor propio"); return 0; }
    NSSize z = vc.view.fittingSize; if (z.width < 50 || z.height < 50) z = vc.view.frame.size; if (vc.preferredContentSize.width > 50) z = vc.preferredContentSize;
    NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(200, 200, MAX(z.width, 200), MAX(z.height, 100)) styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable backing:NSBackingStoreBuffered defer:NO];
    w.title = au.audioUnitName ?: @"Plugin"; w.contentViewController = vc;
    if (show > 0) { [w makeKeyAndOrderFront:nil]; [NSApp activateIgnoringOtherApps:YES]; } else [w orderBack:nil];
    done = NO; wait_for(&done, show > 0 ? show : 1.0);
    say(@"editor", @{@"class": NSStringFromClass(vc.view.class), @"width": @(vc.view.bounds.size.width), @"height": @(vc.view.bounds.size.height)});
    if (png) {
        NSBitmapImageRep *rep = [vc.view bitmapImageRepForCachingDisplayInRect:vc.view.bounds]; [vc.view cacheDisplayInRect:vc.view.bounds toBitmapImageRep:rep];
        say(@"editor_png", @([[rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:@(png) atomically:YES]));
    }
    return 0;
} }
