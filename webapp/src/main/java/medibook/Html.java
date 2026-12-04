package medibook;

import java.math.BigDecimal;
import java.math.RoundingMode;

public final class Html {

    private Html() { }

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

    public static String money(double amount) {
        BigDecimal v = BigDecimal.valueOf(amount).setScale(2, RoundingMode.HALF_UP);
        return v.toPlainString() + " EGP";
    }

    public static String clean(String s) {
        return s == null ? "" : s.trim();
    }
}
