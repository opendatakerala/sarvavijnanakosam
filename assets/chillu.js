/*
 * Atomic chillu normaliser.
 * The six replacements below are the conversion logic of the NScience
 * "Online Chillu Converter" (https://www.nscience.in/p/chillu-convertor.html):
 *   consonant + virama (U+0D4D) + ZWJ (U+200D)  ->  atomic chillu (U+0D7A–U+0D7F)
 * Two safety steps are added around it:
 *   - Unicode NFC, so vowel signs typed as two code points (െ + ാ) match ൊ
 *   - legacy "ന്‍റ" (na + virama + ZWJ + rra) becomes "ന്റ", the standard
 *     encoding of the nta conjunct, instead of a chillu-n followed by rra
 */
(function (global) {
  function toAtomic(text) {
    if (!text) return '';
    text = String(text).normalize('NFC');
    text = text.replace(/ന്‍റ/g, 'ന്റ'); // ന്‍റ -> ന്റ
    text = text.replace(/ണ്‍/g, 'ൺ'); // ൺ
    text = text.replace(/ന്‍/g, 'ൻ'); // ൻ
    text = text.replace(/ര്‍/g, 'ർ'); // ർ
    text = text.replace(/ല്‍/g, 'ൽ'); // ൽ
    text = text.replace(/ള്‍/g, 'ൾ'); // ൾ
    text = text.replace(/ക്‍/g, 'ൿ'); // ൿ
    return text;
  }
  // Search key: atomic chillus, lower case, no ZWJ/ZWNJ, collapsed spaces.
  function searchKey(text) {
    return toAtomic(text).toLowerCase().replace(/[‌‍]/g, '').replace(/\s+/g, ' ').trim();
  }
  global.Chillu = { toAtomic: toAtomic, searchKey: searchKey };
})(window);
