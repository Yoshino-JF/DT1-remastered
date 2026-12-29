import org.retrodroid.offline.LocalValue;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;

public final class LocalValueCheck {
    private static void check(boolean result) {
        if (!result) throw new AssertionError();
    }
    public static void main(String[] args) {
        LocalValue absent = new LocalValue(null);
        check(absent.getSource() == 0 && absent.asString().isEmpty() && absent.asLong() == 0
              && !absent.asBoolean() && absent.asDouble() == 0 && absent.asByteArray().length == 0);
        check(new LocalValue("").getSource() == 1);
        check(new LocalValue("  On ").asBoolean() && !new LocalValue("0").asBoolean());
        check(new LocalValue(" 42 ").asLong() == 42 && new LocalValue("-0.25").asDouble() == -0.25);
        check(Arrays.equals(new LocalValue("中文").asByteArray(), "中文".getBytes(StandardCharsets.UTF_8)));
        try {
            new LocalValue("invalid").asBoolean();
            throw new AssertionError();
        } catch (IllegalArgumentException expected) {}
        System.out.println("PASS local sources, missing values, UTF-8 and scalar conversions");
    }
}
