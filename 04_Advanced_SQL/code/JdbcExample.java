// JDBC example (illustrative; needs a JDBC driver and a running database).
// Compile/run with the driver on the classpath. Shown with try-with-resources (Java 7+, JDBC 4+).
import java.sql.*;

public class JdbcExample {
    public static void main(String[] args) {
        String url = "jdbc:postgresql://localhost:5432/univdb";       // change for your DBMS
        try (Connection conn = DriverManager.getConnection(url, "user", "password");
             Statement stmt = conn.createStatement()) {

            conn.setAutoCommit(false);                                  // group statements into one transaction
            stmt.executeUpdate("insert into instructor values ('77987','Kim','Physics',98000)");

            // PreparedStatement: always use it for user input (prevents SQL injection)
            try (PreparedStatement p = conn.prepareStatement("insert into instructor values (?,?,?,?)")) {
                p.setString(1, "88877"); p.setString(2, "Perry"); p.setString(3, "Finance"); p.setInt(4, 125000);
                p.executeUpdate();
            }
            ResultSet rs = stmt.executeQuery("select dept_name, avg(salary) from instructor group by dept_name");
            while (rs.next()) {
                System.out.println(rs.getString("dept_name") + " " + rs.getFloat(2));
            }
            conn.commit();                                              // or conn.rollback();
        } catch (SQLException e) {
            System.out.println("SQLException : " + e);
        }
    }
}
