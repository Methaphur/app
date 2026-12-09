package in.ac.niser.sdg.app;

import android.Manifest;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.os.Build;
import android.util.Log;
import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;
import androidx.core.content.ContextCompat;
import androidx.work.Constraints;
import androidx.work.ExistingPeriodicWorkPolicy;
import androidx.work.NetworkType;
import androidx.work.PeriodicWorkRequest;
import androidx.work.WorkManager;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.TimeUnit;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * Asks the server for alerts every so often, even while the app is closed.
 *
 * There is no push service: the server is only on the campus network. The token
 * used here is good for nothing but this, since it's sent unencrypted on whatever
 * Wi-Fi the phone is on. See Device in backend/notifications/models.py.
 */
final class Alerts {

    static final String EXTRA_PATH = "alert-path";
    static final String EXTRA_ID = "alert-id";

    private static final String WORK = "alerts";
    private static final int TIMEOUT_MS = 15_000;
    private static final int MAX_BYTES = 256 * 1024;
    private static final int TEST_ID = 0;

    /** People can choose a sound and so on for each, in Android's settings. The server uses these names too. */
    private static final String[][] CHANNELS = {
        { "listings", "New listings" },
        { "lnf", "Lost & Found" },
        { "careers", "Careers" },
        { "events", "Events" },
        { "selling", "Things you're selling" },
        { "buying", "Things you want to buy" },
    };

    private Alerts() {}

    static SharedPreferences saved(Context context) {
        return context.getSharedPreferences("alerts", Context.MODE_PRIVATE);
    }

    // --- Starting and stopping ---

    /** `account` says whose alerts these are. */
    static synchronized void start(Context context, String account, String server, String token) {
        saved(context).edit().clear()
            .putString("account", account)
            .putString("server", server)
            .putString("token", token)
            .apply();
    }

    static void schedule(Context context, int minutes) {
        createChannels(context);
        PeriodicWorkRequest work = new PeriodicWorkRequest.Builder(AlertWorker.class, minutes, TimeUnit.MINUTES)
            // The server can't be reached on mobile data.
            .setConstraints(new Constraints.Builder().setRequiredNetworkType(NetworkType.UNMETERED).build())
            .build();
        WorkManager.getInstance(context).enqueueUniquePeriodicWork(WORK, ExistingPeriodicWorkPolicy.UPDATE, work);
    }

    static synchronized void stop(Context context) {
        saved(context).edit().clear().apply();
        WorkManager.getInstance(context).cancelUniqueWork(WORK);
        // They may be another person's.
        NotificationManagerCompat.from(context).cancelAll();
    }

    // --- Checking ---

    static synchronized void check(Context context) {
        SharedPreferences saved = saved(context);
        String server = saved.getString("server", null);
        String token = saved.getString("token", null);
        if (server == null || token == null) return;
        try {
            URL url = new URL(server + "/api/notifications/alerts/?after=" + saved.getLong("last", 0));
            HttpURLConnection connection = (HttpURLConnection) url.openConnection();
            try {
                connection.setConnectTimeout(TIMEOUT_MS);
                connection.setReadTimeout(TIMEOUT_MS);
                // To a Wi-Fi login page, for example.
                connection.setInstanceFollowRedirects(false);
                connection.setRequestProperty("Authorization", "Device " + token);
                int status = connection.getResponseCode();
                if (status == 200) {
                    showAll(context, new JSONArray(read(connection.getInputStream())));
                    saved.edit().putLong("checked", System.currentTimeMillis()).apply();
                } else if (status == 401 && "Device".equals(connection.getHeaderField("WWW-Authenticate"))) {
                    // Logged out. The header shows that it's our server saying so.
                    stop(context);
                }
            } finally {
                connection.disconnect();
            }
        } catch (IOException | JSONException error) {
            // Most likely not on campus. There will be another chance.
            Log.i("Alerts", "Could not check for alerts: " + error);
        }
    }

    private static String read(InputStream stream) throws IOException {
        try (InputStream input = stream) {
            ByteArrayOutputStream output = new ByteArrayOutputStream();
            byte[] buffer = new byte[8192];
            for (int n; (n = input.read(buffer)) > 0; ) {
                output.write(buffer, 0, n);
                if (output.size() > MAX_BYTES) throw new IOException("Too long");
            }
            return new String(output.toByteArray(), StandardCharsets.UTF_8);
        }
    }

    private static void showAll(Context context, JSONArray alerts) throws JSONException {
        for (int i = 0; i < alerts.length(); i++) {
            JSONObject alert = alerts.getJSONObject(i);
            long id = alert.getLong("id");
            show(context, id, alert.getString("channel"), alert.getString("title"), alert.getString("body"), alert.getString("path"));
            // One at a time, so that none is shown twice if a later one fails.
            saved(context).edit().putLong("last", id).apply();
        }
    }

    // --- Showing ---

    static boolean allowed(Context context) {
        return NotificationManagerCompat.from(context).areNotificationsEnabled();
    }

    private static void createChannels(Context context) {
        NotificationManager manager = context.getSystemService(NotificationManager.class);
        for (String[] channel : CHANNELS) {
            manager.createNotificationChannel(new NotificationChannel(channel[0], channel[1], NotificationManager.IMPORTANCE_DEFAULT));
        }
    }

    static void showTest(Context context) {
        createChannels(context);
        show(context, TEST_ID, "listings", "It works", "This is what an alert looks like.", "/notifications");
    }

    private static void show(Context context, long id, String channel, String title, String body, String path) {
        if (
            Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) return;
        Intent open = new Intent(context, MainActivity.class)
            .setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP)
            .putExtra(EXTRA_PATH, path)
            .putExtra(EXTRA_ID, id);
        PendingIntent tap = PendingIntent.getActivity(
            context, (int) id, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );
        NotificationManagerCompat.from(context).notify((int) id, new NotificationCompat.Builder(context, channel)
            .setSmallIcon(R.drawable.ic_alert)
            .setColor(0xFFF7941D)
            .setContentTitle(title)
            .setContentText(body)
            .setStyle(new NotificationCompat.BigTextStyle().bigText(body))
            .setContentIntent(tap)
            .setAutoCancel(true)
            .build());
    }
}
