import pymysql, os
from dotenv import load_dotenv
load_dotenv()
c = pymysql.connect(host=os.getenv("MYSQL_HOST"), port=int(os.getenv("MYSQL_PORT", 3306)),
                    user=os.getenv("MYSQL_USER"), password=os.getenv("MYSQL_PASSWORD"),
                    database=os.getenv("MYSQL_DATABASE"), charset="utf8mb4")
cur = c.cursor()
cur.execute("show columns from cq_user")
print([r[0] for r in cur.fetchall()])
cur.execute("""select e.id, e.comment, e.teacher_id, u.real_name, e.evaluated_at
from cq_evaluation e left join cq_user u on u.id=e.teacher_id
join cq_evaluation_photo p on p.evaluation_id=e.id where e.student_id=2""")
for r in cur.fetchall():
    print(r)
c.close()
