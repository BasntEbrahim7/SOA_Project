package medibook;


public final class Config {

    private Config() { }

    public static final int T = 14;

    public static final String CLINIC_NAME = "MediBook-" + T;

    public static final String APPOINTMENT_URL  = "http://localhost:5001";
    public static final String DOCTOR_URL       = "http://localhost:5002";
    public static final String BILLING_URL      = "http://localhost:5003";
    public static final String PATIENT_URL      = "http://localhost:5004";
    public static final String NOTIFICATION_URL = "http://localhost:5005";

    public static final int TIMEOUT_SECONDS = 3;

    public static final String SESSION_PATIENT_ID   = "patient_id";
    public static final String SESSION_PATIENT_NAME = "patient_name";

    public static final String UNAVAILABLE_MESSAGE =
            "This service is temporarily unavailable, please try again";
}
