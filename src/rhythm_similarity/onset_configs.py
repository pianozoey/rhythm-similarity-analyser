"""Named onset-detection configurations.

``DEFAULT`` is ``OnsetSettings()``. Since 18 December 2026 it includes Option 1:
a peak must also be at least as high as the next 29 ms of the curve
(``post_max_s = 0.03``, 6 frames at 22,050 Hz and a 128-sample hop).

``BASELINE`` is the earlier default, identical except ``post_max_s = 0``. It is
kept so that earlier results can be reproduced and compared. The development
plots, onset files and listening review made before 18 December 2026's change
used BASELINE.

See docs/onset_detection.md, "Forward-looking peak comparison", for why the
change was made, what it fixes, what it costs, and what it leaves unresolved.
"""

from dataclasses import replace

from rhythm_similarity.onsets import OnsetSettings

DEFAULT = OnsetSettings()

# Only post_max_s differs. The 35 ms minimum gap (wait_s), delta, averaging
# windows, spectrogram settings and the unset min_strength_db are the same.
BASELINE = replace(DEFAULT, post_max_s=0.0)
