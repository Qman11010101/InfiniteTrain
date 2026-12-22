using UnityEngine;

// Editor-only comparison rig. VRChat strips plain MonoBehaviours, so this never runs in an uploaded world.
public class TunnelWidthTest : MonoBehaviour
{
    const float LightCullDistance = 60f;

    public GameObject[] tunnels;
    public Transform[] movingParts;
    public float[] loopLengths;
    public string[] labels;
    public Light[] culledLights;
    public Transform view;
    public float speedKmh = 120f;

    int current;
    float travelled, yaw = 40f, pitch;

    void Start() => Show(0);

    void Update()
    {
        for (int i = 0; i < tunnels.Length; i++)
            if (Input.GetKeyDown(KeyCode.Alpha1 + i)) Show(i);
        if (Input.GetKeyDown(KeyCode.UpArrow)) speedKmh = Mathf.Min(200f, speedKmh + 10f);
        if (Input.GetKeyDown(KeyCode.DownArrow)) speedKmh = Mathf.Max(0f, speedKmh - 10f);
        if (Input.GetMouseButton(1))
        {
            yaw += Input.GetAxis("Mouse X") * 3f;
            pitch = Mathf.Clamp(pitch - Input.GetAxis("Mouse Y") * 3f, -80f, 80f);
        }
        view.localRotation = Quaternion.Euler(pitch, yaw, 0f);
        Advance(Time.deltaTime);
    }

    public void Show(int index)
    {
        current = index;
        for (int i = 0; i < tunnels.Length; i++) tunnels[i].SetActive(i == index);
    }

    public void Advance(float seconds)
    {
        // Every loop length divides the longest one (last), so wrapping there is seamless for all.
        travelled = Mathf.Repeat(travelled + speedKmh / 3.6f * seconds, loopLengths[loopLengths.Length - 1]);
        for (int i = 0; i < movingParts.Length; i++)
            movingParts[i].localPosition = Vector3.back * Mathf.Repeat(travelled, loopLengths[i]);
        foreach (var l in culledLights) l.enabled = Mathf.Abs(l.transform.position.z) < LightCullDistance;
    }

    void OnGUI()
    {
        GUI.Box(new Rect(10, 10, 330, 90),
            $"{labels[current]}   {speedKmh:0} km/h\n\n1 / 2 / 3 : トンネルの切り替え\n↑ / ↓ : 速度を10km/hずつ変更\n右ドラッグ : 見回す");
    }
}
