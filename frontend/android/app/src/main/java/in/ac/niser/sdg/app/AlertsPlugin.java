package in.ac.niser.sdg.app;

import android.Manifest;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.provider.Settings;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;

/** Lets the app's pages control the alerts. Its other half is src/native/alerts.ts. */
@CapacitorPlugin(
    name = "Alerts",
    permissions = @Permission(alias = "notifications", strings = { Manifest.permission.POST_NOTIFICATIONS })
)
public class AlertsPlugin extends Plugin {

    /** Android never checks more often than this. */
    private static final int MIN_MINUTES = 15;

    @Override
    public void load() {
        handleTap(getActivity().getIntent());
    }

    @Override
    protected void handleOnNewIntent(Intent intent) {
        super.handleOnNewIntent(intent);
        handleTap(intent);
    }

    /** Someone tapped an alert. */
    private void handleTap(Intent intent) {
        String path = intent == null ? null : intent.getStringExtra(Alerts.EXTRA_PATH);
        if (path == null) return;
        // Android repeats the last tap when the app is opened from the list of recent ones.
        if ((intent.getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) != 0) return;
        JSObject data = new JSObject();
        data.put("path", path);
        data.put("id", intent.getLongExtra(Alerts.EXTRA_ID, 0));
        // So that turning the phone round doesn't do it again.
        intent.removeExtra(Alerts.EXTRA_PATH);
        notifyListeners("open", data, true);
    }

    /** Whose alerts these are, if anyone's, and how it's going. */
    @PluginMethod
    public void status(PluginCall call) {
        JSObject status = new JSObject();
        status.put("account", Alerts.saved(getContext()).getString("account", ""));
        // When it last reached the server, or 0.
        status.put("checked", Alerts.saved(getContext()).getLong("checked", 0));
        status.put("allowed", Alerts.allowed(getContext()));
        call.resolve(status);
    }

    @PluginMethod
    public void start(PluginCall call) {
        String account = call.getString("account");
        String server = call.getString("server");
        String token = call.getString("token");
        if (account == null || server == null || token == null) {
            call.reject("Something is missing");
            return;
        }
        Alerts.start(getContext(), account, server, token);
        call.resolve();
    }

    @PluginMethod
    public void schedule(PluginCall call) {
        Alerts.schedule(getContext(), Math.max(MIN_MINUTES, call.getInt("minutes", MIN_MINUTES)));
        call.resolve();
    }

    @PluginMethod
    public void stop(PluginCall call) {
        Alerts.stop(getContext());
        call.resolve();
    }

    /** Check right away. */
    @PluginMethod
    public void check(PluginCall call) {
        new Thread(() -> {
            Alerts.check(getContext());
            call.resolve();
        }).start();
    }

    @PluginMethod
    public void showTest(PluginCall call) {
        Alerts.showTest(getContext());
        call.resolve();
    }

    /** Asks to be allowed to show alerts, if Android needs that. */
    @PluginMethod
    public void ask(PluginCall call) {
        if (Build.VERSION.SDK_INT >= 33 && !Alerts.allowed(getContext())) {
            requestPermissionForAlias("notifications", call, "answered");
        } else {
            answered(call);
        }
    }

    @PermissionCallback
    private void answered(PluginCall call) {
        JSObject result = new JSObject();
        result.put("allowed", Alerts.allowed(getContext()));
        call.resolve(result);
    }

    /** Android's settings for the app's alerts. */
    @PluginMethod
    public void openSettings(PluginCall call) {
        getActivity().startActivity(
            new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, getContext().getPackageName())
        );
        call.resolve();
    }

    /** Android's settings for the app itself, including how much battery it may use. */
    @PluginMethod
    public void openAppSettings(PluginCall call) {
        getActivity().startActivity(
            new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", getContext().getPackageName(), null))
        );
        call.resolve();
    }
}
