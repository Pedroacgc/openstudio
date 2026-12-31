/* Audio files dragged from Finder onto the studio window. The window belongs to the toolkit, which knows
 * nothing about files, so its view learns here to receive them. Everything runs on the main thread. What
 * a drop means is decided in Blood (`app/drop.blood`). macOS only. */
#import <AppKit/AppKit.h>
#import <objc/runtime.h>

enum { AWAY, OVER, LANDED };

static struct {
    __weak NSView *view;
    int phase;
    NSPoint at;                            /* points from the top left corner of the view */
    NSArray<NSURL *> *files;
} D;

static NSArray<NSURL *> *sounds(NSPasteboard *p) {
    return [p readObjectsForClasses:@[NSURL.class] options:@{NSPasteboardURLReadingFileURLsOnlyKey: @YES, NSPasteboardURLReadingContentsConformToTypesKey: @[@"public.audio"]}];
}

static void follow(NSView *v, id<NSDraggingInfo> i) {
    NSPoint p = [v convertPoint:i.draggingLocation fromView:nil];
    D.at = NSMakePoint(p.x, v.isFlipped ? p.y : v.bounds.size.height - p.y);
}

static NSDragOperation entered(NSView *v, SEL s, id<NSDraggingInfo> i) {
    if (D.phase == LANDED) return NSDragOperationNone;
    D.files = sounds(i.draggingPasteboard);
    if (!D.files.count) return NSDragOperationNone;
    D.phase = OVER;
    follow(v, i);
    return NSDragOperationCopy;
}
static NSDragOperation updated(NSView *v, SEL s, id<NSDraggingInfo> i) {
    if (D.phase != OVER) return NSDragOperationNone;
    follow(v, i);
    return NSDragOperationCopy;
}
static void left(NSView *v, SEL s, id<NSDraggingInfo> i) { if (D.phase == OVER) { D.phase = AWAY; D.files = nil; } }
static BOOL ready(NSView *v, SEL s, id<NSDraggingInfo> i) { return D.phase == OVER; }
static BOOL landed(NSView *v, SEL s, id<NSDraggingInfo> i) {
    if (D.phase != OVER) return NO;
    follow(v, i);
    D.phase = LANDED;
    return YES;
}

/* Lets the biggest window of the program receive files. Cheap to call again. */
static void watch(void) {
    if (D.view.window.isVisible) return;
    NSWindow *best = nil;
    for (NSWindow *w in NSApp.windows)
        if (w.isVisible && w.contentView && (!best || w.frame.size.width * w.frame.size.height > best.frame.size.width * best.frame.size.height)) best = w;
    NSView *v = best.contentView;
    if (!v) return;
    /* Only this view changes: its class gets a child of the same size that knows what a drop is. */
    Class c = objc_allocateClassPair(object_getClass(v), "BdawDropView", 0);
    if (!c) c = NSClassFromString(@"BdawDropView");
    else {
        class_addMethod(c, @selector(draggingEntered:), (IMP)entered, "Q@:@");
        class_addMethod(c, @selector(draggingUpdated:), (IMP)updated, "Q@:@");
        class_addMethod(c, @selector(draggingExited:), (IMP)left, "v@:@");
        class_addMethod(c, @selector(prepareForDragOperation:), (IMP)ready, "B@:@");
        class_addMethod(c, @selector(performDragOperation:), (IMP)landed, "B@:@");
        objc_registerClassPair(c);
    }
    if (!c || (object_getClass(v) != c && class_getSuperclass(c) != object_getClass(v))) return;
    object_setClass(v, c);
    [v registerForDraggedTypes:@[NSPasteboardTypeFileURL]];
    D.view = v;
    D.phase = AWAY;
}

/* 0 nothing, 1 files over the window, 2 files let go. out = x, y, width and height of the view, files. */
uint32_t bdawn_drop_look(float *out, size_t n) {
    watch();
    NSView *v = D.view;
    if (!v || n < 5) return AWAY;
    out[0] = D.at.x; out[1] = D.at.y; out[2] = v.bounds.size.width; out[3] = v.bounds.size.height; out[4] = D.files.count;
    return D.phase;
}

/* The paths of what was let go, one per line, and forgets them. A name with a line break is left out. */
uint64_t bdawn_drop_take(uint8_t *out, size_t cap) {
    size_t n = 0;
    if (D.phase == LANDED) for (NSURL *u in D.files) {
        const char *p = u.path.UTF8String;
        size_t len = p ? strlen(p) : 0;
        if (!len || strchr(p, '\n') || n + len + 1 > cap) continue;
        memcpy(out + n, p, len);
        n += len;
        out[n++] = '\n';
    }
    D.phase = AWAY;
    D.files = nil;
    return n;
}

/* For tests: the same calls the system makes, without a mouse. */
@interface BdawFakeDrag : NSObject
@property NSPoint draggingLocation;
@property(strong) NSPasteboard *draggingPasteboard;
@end
@implementation BdawFakeDrag
@end

/* Drags `paths`, one per line, over a place and lets go when `let` is 1. Returns 1 if the window takes them. */
uint32_t bdawn_drop_fake(const char *paths, float x, float y, uint32_t let) {
    watch();
    NSView *v = D.view;
    if (!v) return 0;
    BdawFakeDrag *f = [BdawFakeDrag new];
    f.draggingPasteboard = [NSPasteboard pasteboardWithUniqueName];
    NSMutableArray *all = [NSMutableArray new];
    for (NSString *p in [@(paths) componentsSeparatedByString:@"\n"]) if (p.length) [all addObject:[NSURL fileURLWithPath:p]];
    [f.draggingPasteboard writeObjects:all];
    f.draggingLocation = [v convertPoint:NSMakePoint(x, v.isFlipped ? y : v.bounds.size.height - y) toView:nil];
    id<NSDraggingDestination> to = (id)v;
    id<NSDraggingInfo> i = (id)f;
    uint32_t ok = [to draggingEntered:i] == NSDragOperationCopy && [to draggingUpdated:i] == NSDragOperationCopy;
    if (ok && let) ok = [to prepareForDragOperation:i] && [to performDragOperation:i];
    [f.draggingPasteboard releaseGlobally];
    return ok;
}
