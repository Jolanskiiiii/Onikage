# ONIKAGE Visual Consistency Pass

Based on the supplied Kagehama gameplay screenshot.

## Changes
- Normalized common enemy and spectral sprite render heights so they no longer overpower Akihiro at normal encounter scale.
- Kept guardian sprites larger than standard enemies, but reduced their raw source scale.
- Applied a restrained, consistent color grade to the six regional ground atlases and environment prop PNGs. Pixel edges and transparency are preserved.
- No map geometry, collision, quests, NPC dialogue, or save data was intentionally changed.

## Notes
- This is a visual consistency pass, not a complete replacement of the art direction.
- Pygame runtime screenshot validation is still required on the target Windows machine.
- If any boss feels too small or a region looks too muted, tune that region or archetype individually rather than applying another global scale.
