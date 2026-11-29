package lab;
/** Explicit runtime selection. Default remains the preserved TensorFlow/Keras checkpoint. */
final class DetectorBackend {
    static boolean floatLite(){String value=System.getProperty("lab.detectorBackend","tensorflow");if(value.equals("tensorflow"))return false;if(value.equals("litert-float"))return true;throw new IllegalArgumentException("Unknown detector backend: "+value);}
    static String python(){return floatLite()?".venv-litert/Scripts/python.exe":".venv-yamnet/Scripts/python.exe";}
    static String worker(){return floatLite()?"backend/litert_detection_worker.py":"backend/detection_worker.py";}
    static String label(){return floatLite()?"YAMNet · same-HDF5 float LiteRT CPU (research)":"YAMNet · original Keras CPU";}
}
