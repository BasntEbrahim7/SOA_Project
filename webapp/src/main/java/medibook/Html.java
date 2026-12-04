package medibook;

import java.math.BigDecimal;
import java.math.RoundingMode;

/** Small helpers used inside JSP pages. */
public final class Html {

    private Html() { }

    /** Makes text safe to print inside HTML (stops script injection). */
    public static String escape(String s) {
        if (s == null) {
            return "";
        }
        StringBuilder sb = new StringBuilder(s.length());
        for (char c : s.toCharArray()) {
            switch (c) {
                case '&':  sb.append("&amp;");  break;
                case '<':  sb.append("&lt;");   break;
                case '>':  sb.append("&gt;");   break;
                case '"':  sb.append("&quot;"); break;
                case '\'': sb.append("&#39;");  break;
                default:   sb.append(c);
            }
        }
        return sb.toString();
    }

    /** 135 -> "135.00 EGP" (2 decimals + currency, as the assignment asks). */
    public static String money(double amount) {
        BigDecimal v = BigDecimal.valueOf(amount).setScale(2, RoundingMode.HALF_UP);
        return v.toPlainString() + " EGP";
    }

    /** Null-safe trim: null becomes "". */
    public static String clean(String s) {
        return s == null ? "" : s.trim();
    }
}
