# Byron Rembert | Computer Science Portfolio

I graduated from Coastal Carolina University with a B.S. in Computer Science. These eight academic projects cover backend development, parallel computing, robotics and database design.

[View my portfolio PDF](Byron_Rembert_Portfolio.pdf) · [GitHub profile](https://github.com/ByronRembert)

## Software engineering

### 01 · [Course Registration API](course-registration-api/)

**C# · ASP.NET Core · MySQL**

I built an API to look up courses, edit catalog entries and manage general education goals. Follow a course lookup from the [HTTP controller](course-registration-api/Controllers/CourseController.cs) through the [service](course-registration-api/Services/CourseServices.cs) to the [parameterized SQL query](course-registration-api/Repository/CourseRepository.cs).

### 02 · [Parallel Thermal Simulation](thermal-simulation/)

**C · MPI · OpenMP · Pthreads · Python**

Our team compared five ways to simulate heat spreading across a metal plate. I worked on the MPI and hybrid implementations. Each process exchanges the temperatures along its edges with its neighbors so it can calculate the next step.

On a 2,048 × 2,048 grid over 1,000 iterations, four MPI processes averaged **3.71 seconds** compared with **8.15 seconds** for the serial program. That represents a **2.20× speedup** on the test desktop, using three trials per configuration.

[Recorded trials](thermal-simulation/data/benchmarks_desktop.csv) · [Summary by configuration](thermal-simulation/plots/summary.csv) · [Correctness checks](thermal-simulation/code/check_correctness.py)

![Runtime across grid sizes for the best tested configuration of each implementation](thermal-simulation/plots/best_runtime_vs_size.png)

## Robotics and computer vision

I used Python and ROS 2 to coordinate a MasterPi robot's mecanum wheels, arm, gripper and camera.

| Project | What the software does |
| --- | --- |
| 03 · [Autonomous Cube Retrieval](cube-mission/) | Reads a target color, searches for a matching cube and coordinates alignment, pickup and return. |
| 04 · [Green Cube Camera Test](green-cube-camera/) | Uses OpenCV to isolate green regions and report the largest region's share of the camera image. |
| 05 · [MasterPi Robot Dance Routine](masterpi-dance/) | Combines diagonal driving and rotation with timed arm poses, lights and sound. |

## Database design and auditing

| Project | Technical focus |
| --- | --- |
| 06 · [Order History and Audit Trails](mysql-auditing/) | MySQL triggers record meaningful changes. Date-range queries recover the address in effect on each order date. |
| 07 · [Product Categories and Data Migration](mysql-modeling/) | A linking table supports multiple categories per product. Verification queries check for missing and duplicate assignments. |
| 08 · [MongoDB Sales and Review Analysis](mongodb-lab/) | JavaScript aggregation pipelines calculate revenue and combine product ratings with review counts. |

## Running the projects

Each folder contains a README with setup notes. Use disposable databases for the labs because some scripts reset tables or databases. Review the robot's physical configuration with motion disabled before testing.

The API includes a sample schema for local use. The thermal simulation includes team code and recorded desktop results. The projects are independent and can be explored in any order.
