// Port of the sci-search Java highlighter's text-preparation code:
//   - SearchTerm.cleanHtmlString  -> cleanHtmlString  (generates RawText)
//   - QueryProcessor.tagVectorForHtmlString -> tagVector  (generates TagVector)
//
// CRITICAL INVARIANT: cleanHtmlString is LENGTH-PRESERVING. Every Java
// replacement used String.format("%1$-Ns", " "), which pads a replacement to
// the match's character length with trailing spaces. RawText, TagVector, and
// ProcessedText are all indexed by the same UTF-16 offsets at highlight time,
// so they must stay the same length. Java String.length() and JS String.length
// both count UTF-16 code units, so the alignment carries over directly.
//
// Parity note on case-folding: the Java patterns ran with CASE_INSENSITIVE but
// WITHOUT UNICODE_CASE (ASCII-only folding), against an already-lowercased
// string. We lowercase up front and match WITH the JS `i` flag, because some
// patterns carry mixed-case class-name literals ("pageNum", "footRef",
// "textMark", "noPrint") that must match the lowercased text. The one place JS
// `i` diverges from Java is non-ASCII letters (JS folds /Å/i to "å"; Java does
// not), so the accent / smart-quote replacements deliberately drop `i` — see
// FLAGS / FLAGS_NO_I below.

const ITALICS_SPAN = '<span class="italic">';

// Java's \s (without UNICODE_CHARACTER_CLASS) matches ONLY ASCII whitespace:
// space, tab, newline, vertical tab, form feed, carriage return. JavaScript's
// \s additionally matches Unicode whitespace — notably U+00A0 (nbsp) and
// U+FEFF (BOM) — so the two disagree on which characters survive the
// "non-word" blanking rules. We use this ASCII-only class wherever the Java
// source wrote \s so that, e.g., a U+FEFF gets blanked exactly as Java does.
const WS = " \\t\\n\\x0B\\f\\r";

// Case-insensitivity: Java ran these patterns with CASE_INSENSITIVE but WITHOUT
// UNICODE_CASE, i.e. ASCII-only case folding, against an already-lowercased
// string. That matters because several patterns carry mixed-case class-name
// literals ("pageNum", "footRef", "textMark", "noPrint") that must still match
// the lowercased text. So the default flags include `i`. JS's `i`, however,
// does Unicode case folding (e.g. /Å/i matches "å"), which Java's ASCII-only CI
// does not — so the non-ASCII accent / smart-quote replacements below pass
// FLAGS_NO_I to avoid folding characters Java would have left untouched.
const FLAGS = "gims";
const FLAGS_U = "gimsu";
const FLAGS_NO_I = "gms";

// Replace every match with spaces of equal length (Java: %1$-Ns with " ").
function blankOut(s: string, pattern: string, flags = FLAGS): string {
    return s.replace(new RegExp(pattern, flags), (m) => " ".repeat(m.length));
}

// Replace every match with `replace`, left-justified and right-padded with
// spaces to the match length (Java: %1$-Ns with the replacement). Java does
// not truncate when the replacement is longer than the field, and neither do
// we.
function padReplace(s: string, pattern: string, replace: string, flags = FLAGS): string {
    return s.replace(new RegExp(pattern, flags), (m) =>
        replace.length >= m.length ? replace : replace + " ".repeat(m.length - replace.length)
    );
}

// Port of SearchTerm.reducePossessiveAcronymsInString. "U.S.'s" -> "U.S.s "
// (the apostrophe+s, 2 chars, becomes "s ", 2 chars), length preserved.
function reducePossessiveAcronyms(s: string): string {
    return s.replace(new RegExp("(([a-z]{1,2}[.])+)[']s", FLAGS), (_full: string, g1: string) => {
        let replacement = g1.replace(/,/g, "");
        while (replacement.length < g1.length) {
            replacement += " ";
        }
        replacement += "s ";
        return replacement;
    });
}

// Port of SearchTerm.rejoinHyphenatedWordsInString. Reunites a word that was
// split across a page break (hyphen div + break div) so the search index sees
// the whole word.
function rejoinHyphenatedWords(s: string): string {
    const pattern =
        `(</span>[${WS}]*)?` +
        "(<div class=.hyphen.>.*?</div><div class=.break[^>]*>.<a [^>]*>[^<]*" +
        "<b class=.impdf.></b></a><a [^>]*><b class=.imhbll.></b></a></div>)" +
        `((<[^>]*>)?([^<${WS}]*)(</span>)?)`;

    return s.replace(
        new RegExp(pattern, FLAGS),
        (
            _full: string,
            g1: string | undefined,
            g2: string,
            g3: string,
            g4: string | undefined,
            g5: string | undefined,
            g6: string | undefined
        ) => {
            g1 = g1 ?? "";
            g4 = g4 ?? "";
            g5 = g5 ?? "";
            g6 = g6 ?? "";

            let replacement = g3 + g2;

            if (replacement.indexOf(ITALICS_SPAN) >= 0) {
                replacement = g5;
                if (g1.length > 0) replacement += g1;
                if (g4.length > 0) replacement += g4;
                if (g6.length > 0) replacement += g6;
                return replacement + g2;
            }

            return replacement;
        }
    );
}

// Port of SearchTerm.removePunctuation.
function removePunctuation(s: string): string {
    // Thousands-comma in a short number group: blank only the comma.
    s = s.replace(
        new RegExp("(\\d)(,)(([^0-9]|[0-9][^0-9]|[0-9][0-9][^0-9]|[0-9][0-9][0-9][0-9]))", FLAGS),
        (_full: string, g1: string, _g2: string, g3: string) => g1 + " " + g3
    );

    // 1234,567 style: blank the comma.
    s = s.replace(
        new RegExp("(\\d\\d\\d\\d)(,)(\\d\\d\\d)", FLAGS),
        (_full: string, g1: string, _g2: string, g3: string) => g1 + " " + g3
    );

    // URLs: blank the slashes within the matched URL.
    s = s.replace(
        new RegExp(`\\b(([\\w-]+://?|www[.])[^${WS}()<>]+(?:\\([\\w\\d]+\\)|([^\\p{P}\\p{S}${WS}]|/))*)`, FLAGS_U),
        (m: string) => m.replace(/\//g, " ")
    );

    // letter/  -> blank the slash
    s = s.replace(new RegExp("([a-zA-Z])(/)", FLAGS), (_full: string, g1: string) => g1 + " ");

    // /letter  -> blank the slash
    s = s.replace(new RegExp("(/)([a-zA-Z])", FLAGS), (_full: string, _g1: string, g2: string) => " " + g2);

    return s;
}

/**
 * Length-preserving cleanup that strips HTML/markup/punctuation and folds
 * accents to produce the searchable RawText. Faithful port of
 * SearchTerm.cleanHtmlString.
 */
export function cleanHtmlString(html: string): string {
    let s = html.toLowerCase();

    s = blankOut(s, "<html.*</head>");
    s = blankOut(s, "<div id=.ldsurl.*>[^<]*</div>");
    s = blankOut(s, "<div id=.talkcrumb.*>[^<]*</div>");

    s = blankOut(s, "<div class=.next.*?</div>");
    s = blankOut(s, "<div class=.prev.*?</div>");
    s = blankOut(s, "<div class=.pageNum.*?</div>");
    s = blankOut(s, "<span class=.footRef.>[^<]*</span>");
    s = blankOut(s, `<div class=.footnotes.>(.*?<div[${WS}]+class=.footnote.>.*?</div>)*.*?</div>`);
    s = blankOut(s, "<span class=.textMark.>[^<]*</span>");

    s = rejoinHyphenatedWords(s);

    s = blankOut(s, "<div class=.hyphen.>[\\p{Pd}]</div><div class=.break.*?</div>", FLAGS_U);
    s = blankOut(s, "<div class=.break.*?</div>");

    s = blankOut(s, "<span class=.ccontainer.><span class=.citation.*?</span></span>");

    s = blankOut(s, "<script[^/>]+/>");
    s = blankOut(s, "<script[^>]+>.*?</script>");

    s = blankOut(s, "<div[ ]+id=.(skipnav|navheader|contentheader|footer|navigation)[^>]+>.*?</div>");
    s = blankOut(s, "<div[ ]+class=.chapter-pagination[^>]+>.*?</div>");
    s = blankOut(s, "<a[ ]+class=.noPrint[^>]+>.*?</a>");
    s = blankOut(s, "<ul[ ]+class=.mediaformatbar2[^>]+>.*?</ul>");
    s = blankOut(s, "<span[ ]+style=.display:[ ]+none[^>]+>[^<]*</span>");

    s = blankOut(s, "<[^>]+>");

    // Accent / smart-quote folding. These pass FLAGS_NO_I (no `i`) so JS's
    // Unicode case folding does not match characters Java's ASCII-only CI would
    // leave alone — most importantly "Å", which under /Å/i would wrongly fold
    // the lowercase "å" (a distinct character Java never touches here).
    s = padReplace(s, "Å", "A", FLAGS_NO_I);
    s = padReplace(s, "ç", "c", FLAGS_NO_I);
    s = padReplace(s, "ñ", "n", FLAGS_NO_I);

    s = padReplace(s, "[àáãäâā]", "a", FLAGS_NO_I);
    s = padReplace(s, "[èéë]", "e", FLAGS_NO_I);
    s = padReplace(s, "[íï]", "i", FLAGS_NO_I);
    s = padReplace(s, "[óôõöø]", "o", FLAGS_NO_I);
    s = padReplace(s, "[úü]", "u", FLAGS_NO_I);
    s = padReplace(s, "[‘’‚‛]", "'", FLAGS_NO_I);
    s = padReplace(s, "[°“”„‟]", " ", FLAGS_NO_I);

    s = reducePossessiveAcronyms(s);

    s = blankOut(s, " ");
    s = blankOut(s, "[-\\p{Pd}]", FLAGS_U);
    s = blankOut(s, ":");
    s = blankOut(s, "[.][.]+");

    s = blankOut(s, "&([a-z]{1,7}|#[0-9]{1,5});");

    s = removePunctuation(s);

    // Allowed characters: [a-z0-9_], embedded: [,/.']
    s = blankOut(s, `[^a-z0-9_${WS}]+([${WS}]|$)`);
    s = blankOut(s, `(^|[${WS}])[^a-z0-9_${WS}]+`);

    s = blankOut(s, "\\['");
    s = blankOut(s, '["!?()=\\[\\]]');
    s = blankOut(s, "[,.](\\s|$)");

    return s;
}

/**
 * Build the tag vector for ProcessedText: one byte per UTF-16 code unit, 1 if
 * the character is part of an HTML tag (between '<' and '>', inclusive), else
 * 0. Faithful port of QueryProcessor.tagVectorForHtmlString; returned as a
 * Buffer for storage in the TagVector blob column.
 */
export function tagVector(html: string): Buffer {
    const length = html.length;
    const vector = Buffer.alloc(length);
    let inTag = false;

    for (let i = 0; i < length; i++) {
        const c = html.charCodeAt(i);

        if (c === 0x3c /* < */) {
            inTag = true;
            vector[i] = 1;
        } else if (c === 0x3e /* > */) {
            inTag = false;
            vector[i] = 1;
        } else if (inTag) {
            vector[i] = 1;
        } else {
            vector[i] = 0;
        }
    }

    return vector;
}
