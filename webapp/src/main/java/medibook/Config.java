package medibook;

/**
 * All settings of the web app in ONE place (ground rule 6: no hard-coded URLs
 * scattered in the code). If a port changes, we change it here only.
 */
public final class Config {

    private Config() { }

    // TODO: put your TEAM number here when you receive it
    public static final int T = 7;

    public static final String CLINIC_NAME = "MediBook-" + T;

    // Base URLs of the Flask services
    public static final String APPOINTMENT_URL  = "http://localhost:5001";
    public static final String DOCTOR_URL       = "http://localhost:5002";
    public static final String BILLING_URL      = "http://localhost:5003";
    public static final String PATIENT_URL      = "http://localhost:5004";
    public static final String NOTIFICATION_URL = "http://localhost:5005";

    // Timeout for every call to a service (seconds)
    public static final int TIMEOUT_SECONDS = 3;

    // Names of the values we keep in the HttpSession
    public static final String SESSION_PATIENT_ID   = "patient_id";
    public static final String SESSION_PATIENT_NAME = "patient_name";

    // Message shown when a service is down
    public static final String UNAVAILABLE_MESSAGE =
            "This service is temporarily unavailable, please try again";
}
