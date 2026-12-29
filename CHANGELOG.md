# NewtonDelve changelog

The version is set in `src/views.ns` (`kHvVersion`) and shown in the About slip.
When you build a release, set the same number in NTK's Project Settings.

## 1.0.4 (2026-12-28)

- Fits the screen sideways when the button bar is at the side. The last column
  of buttons (Stairs, Worn, Dig, Me) and the Hall button were cut off.

## 1.0.3 (2026-12-26)

- Tapping stairs takes them, whether you're far away, beside them or on them.
  The Stairs button walks there and takes them in one go.
- Explore in town heads for the mine.

## 1.0.2 (2026-12-26)

- Lists (New, Pack, Worn, Cast, shops...) open on a real Newton. They failed
  with "View missing viewBounds".
- Buttons no longer touch each other.
- The build now stops if a method is called that doesn't exist, and the
  simulated Newton is as strict about viewBounds as the real one.

## 1.0.1 (2026-12-26)

- The package is 57 KB smaller (255 KB), so it installs with less free space.
  Einstein needs twice the package's size while installing, and seems to report
  -10061 when it runs short.
- The suggested name can be edited safely.

## 1.0.0 (2026-12-26)

- First version: the whole of HollyDelve, played with the pen.
