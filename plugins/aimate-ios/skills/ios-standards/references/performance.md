# Performance

Read when code touches lists or other scrolling screens, images, custom layouts, or the state a large view observes. Report the mechanism the code shows: what work runs, how often, and for which views. A claim about how slow it is needs a measurement (Instruments, `Self._printChanges()`); without one, the size of the cost is a gap.

## SwiftUI Updates

- A view reads only the state it shows. When the item collection and fast-changing flags (loading, pagination, selection) sit in one observed value, such as an enum with the items as an associated value, every flag change re-evaluates the whole list and diffs every row. Keep fast-changing state in its own property, or in the view that shows it.
- `body` and `App.body` do no formatting, sorting, filtering, or object creation. An initial value passed to `@State` in an initializer is created on every call, even though only the first is kept, so a factory call there (such as making a view model) runs repeatedly.
- `ForEach` identities are unique and stable across pages and reloads.

## List Rows

- Rows stay cheap: no `GeometryReader`, `containerRelativeFrame`, `fixedSize`, or nested `aspectRatio` and `overlay` in every row when a fixed frame or a simpler layout gives the same result.
- Long or unbounded collections use `List` or a lazy stack, not a `VStack` in a `ScrollView`.
- Loading the next page starts from the last rows' appearance, once per page, with one request in flight. A failure, cancellation, or empty page cannot leave a spinner that never asks again.

## Images

- Remote images in lists are downsampled to their displayed size and kept in an in-memory cache. `AsyncImage` offers neither: it decodes the full image and loads it again when a row is recreated. Use the project's image loader, or one with `NSCache` and `CGImageSourceCreateThumbnailAtIndex`.

## Custom Layouts

- Cache repeated expensive layout calculations when useful. Only proposal-independent measurements belong in `makeCache`; compute proposal-dependent measurements in `sizeThatFits` or `placeSubviews`, key cached results by the relevant proposal/bounds, and invalidate them when subviews change.

## Main Actor

- Decoding, image processing, and file work large enough to matter run off the main actor. Small work, such as decoding one page of JSON, does not need to; see the isolation check in `architecture.md`.

## Severity

- `request-for-change`: work that grows with the number of items on every state change or scroll (the whole list re-evaluated per flag change, full-size image decoding per row, a non-lazy unbounded list), or a pagination path that can stall.
- `optional`: a fixed amount of extra work per row or layout pass, without evidence that it matters.
